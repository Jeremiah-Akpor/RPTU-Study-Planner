from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional
from .bucket_resolver import compute_bucket_lp_sum
from .selector_resolver import compute_selector
from .plan_normalize import normalize_plan, build_student_bucket_placements, _build_extra_custom_modules
from .exam_engine import evaluate_exam_rules
import logging

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------


def jl_eval(expr: Any, data: Dict[str, Any]) -> Any:
    """
    Minimal JSONLogic evaluator for our constraint subset.
    - Supports: var, and, or, ==, !=, >, >=, <, <=
    - Strict-none: missing operands never make a comparison pass.
    """
    if expr is None:
        return None

    if isinstance(expr, (int, float, str, bool)):
        return expr

    if isinstance(expr, list):
        return [jl_eval(x, data) for x in expr]

    if not isinstance(expr, dict):
        return expr

    if len(expr) != 1:
        raise ValueError(f"Invalid JSONLogic object (expected 1 key): {expr}")

    op, args = next(iter(expr.items()))
    if not isinstance(args, list):
        args = [args]

    if op == "var":
        if len(args) == 0:
            return None

        path = args[0]
        if isinstance(path, list):
            path = path[0]

        path = str(path)

        if path.startswith("metrics."):
            code = path.split("metrics.", 1)[1]
            metrics_dict = data.get("metrics", {})
            if isinstance(metrics_dict, dict) and code in metrics_dict:
                return metrics_dict.get(code)

        cur = data
        for part in path.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return None
        return cur

    if op == "and":
        seq = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return all(bool(jl_eval(a, data)) for a in seq)

    if op == "or":
        seq = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return any(bool(jl_eval(a, data)) for a in seq)

    a = jl_eval(args[0], data) if len(args) > 0 else None
    b = jl_eval(args[1], data) if len(args) > 1 else None

    if op in ("==", "!=", ">", ">=", "<", "<="):
        if a is None or b is None:
            return False

    try:
        if op == "==":
            return a == b
        if op == "!=":
            return a != b
        if op == ">":
            return a > b
        if op == ">=":
            return a >= b
        if op == "<":
            return a < b
        if op == "<=":
            return a <= b
    except TypeError:
        return False

    raise NotImplementedError(f"Unsupported op: {op}")


def eval_constraint_expr(
    expr_jsonb: Dict[str, Any], metrics_dict: Dict[str, Any]
) -> bool:
    """
    Evaluate constraint JSONLogic against metrics dict.
    Stored JSONLogic uses {"var":"metrics.<code>"} so we provide {"metrics": {...}}.
    """
    try:
        return bool(jl_eval(expr_jsonb or {}, {"metrics": metrics_dict or {}}))
    except Exception:
        return False


def _iter_constraints(ruleset: Any) -> Iterable[Any]:
    """
    Yield constraints from either:
      - dict ruleset: {"constraints": [ {...}, ... ]}
      - model ruleset: ruleset.constraints.all()
    """
    if ruleset is None:
        return []

    if isinstance(ruleset, dict):
        return ruleset.get("constraints") or []

    if hasattr(ruleset, "constraints"):
        try:
            return list(ruleset.constraints.all())
        except Exception:
            try:
                return list(ruleset.constraints)
            except Exception:
                return []

    return []


def _constraint_get(c: Any, key: str, default: Any = None) -> Any:
    """Get attribute from dict constraint or model constraint uniformly."""
    if isinstance(c, dict):
        return c.get(key, default)
    return getattr(c, key, default)


def compute_metrics(plan: dict, ruleset) -> Dict[str, Any]:
    """
    Compute all metric values for a ruleset.
    Returns: {"metric_code": value, ...}
    """
    if (
        isinstance(plan, dict)
        and "metrics" in plan
        and isinstance(plan["metrics"], dict)
    ):
        return dict(plan["metrics"])

    metrics_dict: Dict[str, Any] = {}

    if not ruleset:
        return metrics_dict

    try:
        metrics_list = list(ruleset.metrics.all())
    except Exception:
        try:
            metrics_list = list(ruleset.metrics)
        except Exception:
            metrics_list = []

    for metric in metrics_list:
        metric_type = getattr(metric, "metric_type", None)
        code = metric.code
        if metric_type == "selector":
            try:
                value = compute_selector(plan, metric, ruleset=ruleset)
            except Exception:
                value = None
        else:
            value = compute_bucket_lp_sum(plan, metric)
        metrics_dict[code] = value

    return metrics_dict


def evaluate_constraints(metrics: Dict[str, Any], ruleset: Any) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []

    for c in _iter_constraints(ruleset):
        expr = _constraint_get(c, "expr_jsonb", {}) or {}
        key = _constraint_get(c, "key", None)
        severity = _constraint_get(c, "severity", "error") or "error"


        passed = eval_constraint_expr(expr, metrics or {})

        out.append(
            {
                "key": key,
                "severity": severity,
                "passed": bool(passed),
                "message_de": _constraint_get(c, "message_template_de", "") or "",
                "message_en": _constraint_get(c, "message_template_en", "") or "",
                "expr": expr,
            }
        )

    return out



def _describe_entity(entity: Any, preferred_keys: Optional[List[str]] = None) -> str:
    """
    Provide a compact label for plan/ruleset objects without dumping full payloads.
    """
    if entity is None:
        return "None"

    preferred_keys = (preferred_keys or []) + ["pk", "id", "code", "key"]

    if isinstance(entity, dict):
        for key in preferred_keys:
            if key in entity and entity[key] is not None:
                return f"dict[{key}={entity[key]}]"
        keys = list(entity.keys())[:5]
        if len(entity) > 5:
            keys.append("...")
        return f"dict(keys={keys})"

    for key in preferred_keys:
        if hasattr(entity, key):
            value = getattr(entity, key, None)
            if value is not None:
                return f"{entity.__class__.__name__}({key}={value})"

    return entity.__class__.__name__





def _compute_total_planned_cp(norm_plan: Dict[str, Any]) -> int:
    total = 0
    for mod in (norm_plan or {}).get("modules", []) or []:
        try:
            cp = int(mod.get("credit_points") or 0)
        except Exception:
            cp = 0
        if cp > 0:
            total += cp
    return total


def validate_plan(plan, ruleset, *, student_profile=None, enforce_total_cp: bool = False):
    """Normalize the plan input, compute metrics, and evaluate constraint + exam rule results."""
    t0 = perf_counter()

    ruleset_id = getattr(ruleset, "id", None)

    # Plan shape hints (avoid logging full plan)
    is_dict = isinstance(plan, dict)
    has_buckets = bool(is_dict and "buckets" in plan)
    has_modules = bool(is_dict and "modules" in plan)

    logger.debug(
        "validate_plan: start ruleset_id=%s plan_is_dict=%s has_buckets=%s has_modules=%s",
        ruleset_id,
        is_dict,
        has_buckets,
        has_modules,
    )

    # ---- Normalize -----------------------------------------------------------
    norm_plan = None
    if is_dict and has_buckets and has_modules:
        logger.debug("validate_plan: normalizing plan ruleset_id=%s", ruleset_id)
        try:
            #  Inject student bucket placements
            extra_bucket_placements = build_student_bucket_placements(
                student_profile=student_profile,
                ruleset=ruleset,
            )
            
            # Inject student custom modules
            extra_custom_modules = _build_extra_custom_modules(student_profile, ruleset)
            norm_plan = normalize_plan(
                plan,
                ruleset=ruleset,
                extra_bucket_placements=extra_bucket_placements,
                extra_custom_modules=extra_custom_modules,
            )
        except Exception:
            logger.exception("validate_plan: normalize_plan failed ruleset_id=%s", ruleset_id)
            raise

    # Only after normalization: estimate module count safely
    modules_count = None
    try:
        if isinstance(norm_plan, dict) and isinstance(norm_plan.get("modules"), list):
            modules_count = len(norm_plan["modules"])
    except Exception:
        modules_count = None

    logger.debug(
        "validate_plan: normalized ruleset_id=%s modules_count=%s plan_desc=%s ruleset_desc=%s",
        ruleset_id,
        modules_count,
        _describe_entity(norm_plan),
        _describe_entity(ruleset),
    )

    # ---- Metrics -------------------------------------------------------------
    try:
        metrics = compute_metrics(norm_plan, ruleset=ruleset)
    except Exception:
        logger.exception("validate_plan: compute_metrics failed ruleset_id=%s", ruleset_id)
        raise

    #  Logging keys/counts.
    try:
        metric_keys = list(metrics.keys()) if isinstance(metrics, dict) else None
        metrics_count = len(metric_keys) if metric_keys is not None else None
    except Exception:
        metric_keys = None
        metrics_count = None

    logger.debug(
        "validate_plan: metrics computed ruleset_id=%s metrics_count=%s metric_keys=%s",
        ruleset_id,
        metrics_count,
        metric_keys,
    )

    # ---- Constraints ---------------------------------------------------------
    try:
        constraint_results = evaluate_constraints(metrics, ruleset)
    except Exception:
        logger.exception("validate_plan: evaluate_constraints failed ruleset_id=%s", ruleset_id)
        raise
    
    # Enforce total credit points if requested
    if enforce_total_cp and getattr(ruleset, "required_total_credit_points", None):
        required_cp = ruleset.required_total_credit_points or 0
        planned_cp = _compute_total_planned_cp(norm_plan or {})
        constraint_results.append(
            {
                "key": "min.total.credit_points",
                "severity": "error",
                "passed": planned_cp >= required_cp,
                "message_de": (
                    f"Gesamtleistungspunkte müssen mindestens {required_cp} LP betragen."
                ),
                "message_en": (
                    f"Total credit points must be at least {required_cp}."
                ),
                "expr": {
                    ">=": [
                        planned_cp,
                        required_cp,
                    ]
                },
            }
        )

    constraints_count = len(constraint_results or [])
    failed_constraints = sum(1 for r in (constraint_results or []) if not r.get("passed"))
    logger.debug(
        "validate_plan: constraints evaluated ruleset_id=%s constraints_count=%s failed_constraints=%s",
        ruleset_id,
        constraints_count,
        failed_constraints,
    )

    # ---- Exam rules ----------------------------------------------------------
    try:
        exam_results = evaluate_exam_rules(norm_plan, ruleset)
    except Exception:
        logger.exception("validate_plan: evaluate_exam_rules failed ruleset_id=%s", ruleset_id)
        raise

    exams_count = len(exam_results or [])
    failed_exams = sum(1 for r in (exam_results or []) if not r.get("passed"))
    logger.debug(
        "validate_plan: exam rules evaluated ruleset_id=%s exams_count=%s failed_exams=%s",
        ruleset_id,
        exams_count,
        failed_exams,
    )

    # ---- Aggregate -----------------------------------------------------------
    all_results = (constraint_results or []) + (exam_results or [])

    violations = [c for c in all_results if not c.get("passed")]
    errors = [c for c in violations if c.get("severity") == "error"]
    warnings = [c for c in violations if c.get("severity") == "warning"]

    ok = len(errors) == 0
    has_warnings = len(warnings) > 0

    status = "pass" if ok and not has_warnings else ("warn" if ok else "fail")
    passed = status in ("pass", "warn")

    elapsed_ms = int((perf_counter() - t0) * 1000)

   
    logger.info(
        "validate_plan: done ruleset_id=%s status=%s ok=%s passed=%s errors=%s warnings=%s violations=%s elapsed_ms=%s",
        ruleset_id,
        status,
        ok,
        passed,
        len(errors),
        len(warnings),
        len(violations),
        elapsed_ms,
    )

   
    if violations:
        logger.debug(
            "validate_plan: violations detail ruleset_id=%s violations=%s",
            ruleset_id,
            violations,
        )

    return {
        "status": status,
        "passed": passed,
        "ok": ok,
        "has_warnings": has_warnings,
        "metrics": metrics,
        "constraints": constraint_results,
        "violations": violations,
        "exam_rules": exam_results,
        "summary": {"errors": len(errors), "warnings": len(warnings)},
    }
    
