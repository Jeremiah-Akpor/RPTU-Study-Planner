# apps/backend/apps/rules/services/exam_engine.py
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

from apps.catalog.models import PoBucket
from apps.rules.models import ExamRule, ExamRuleKind
from .exams import _eval_max_attempts, _eval_retake_deadline
from .exams import ExamContext
import logging
logger = logging.getLogger("rules.debug")





# ============================================================
# Helpers: bucket ancestors (parent -> child propagation)
# ============================================================


def _bucket_ancestors_by_key(po_version) -> Dict[str, Set[str]]:
    """
    Returns:
      bucket_key -> set({bucket_key, parent_key, grandparent_key, ...})
    Used to implement: "rule on parent applies to child buckets".
    """
    qs = (
        PoBucket.objects.filter(po_version=po_version)
        .select_related("parent", "parent__bucket", "bucket")
    )
    by_key = {b.bucket.key: b for b in qs}
    memo: Dict[str, Set[str]] = {}

    def ancestors(k: str) -> Set[str]:
        if k in memo:
            return memo[k]
        out: Set[str] = set()
        cur = by_key.get(k)
        while cur is not None:
            out.add(cur.bucket.key)
            cur = cur.parent
        memo[k] = out
        return out

    for k in by_key.keys():
        ancestors(k)

    return memo


def _build_scope_indexes(
    modules: List[Dict[str, Any]],
    bucket_anc: Dict[str, Set[str]],
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, List[Dict[str, Any]]]]:
    """
    Build indexes so we do NOT scan all modules for every rule.

    - by_bucket_ancestor[ancestor_bucket_key] -> [module_row, ...]
    - by_specialization[spec_key] -> [module_row, ...]
    """
    by_bucket_ancestor: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_specialization: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for m in modules:
        bkey = (m.get("bucket") or "").strip()
        if bkey:
            for anc in bucket_anc.get(bkey, {bkey}):
                by_bucket_ancestor[anc].append(m)

        for spec in m.get("specializations") or []:
            spec = (spec or "").strip()
            if spec:
                by_specialization[spec].append(m)

    return by_bucket_ancestor, by_specialization


def _scoped_modules_for_rule(rule: ExamRule, ctx: ExamContext) -> List[Dict[str, Any]]:
    """
    Return modules matching rule filters without an O(M) scan per rule.
    Supports:
      - bucket only
      - specialization only
      - both (intersection)
      - none (all)
    """
    bucket_list: Optional[List[Dict[str, Any]]] = None
    spec_list: Optional[List[Dict[str, Any]]] = None

    if rule.bucket_id:
        bucket_list = ctx.by_bucket_ancestor.get(rule.bucket.bucket.key, [])

    if rule.specialization_id:
        spec_list = ctx.by_specialization.get(rule.specialization.key, [])

    if bucket_list is None and spec_list is None:
        return ctx.modules
    if bucket_list is None:
        return spec_list or []
    if spec_list is None:
        return bucket_list or []

    # Intersection: cheap (lists are typically small)
    bucket_ids = {id(x) for x in bucket_list}
    return [m for m in spec_list if id(m) in bucket_ids]


# ============================================================
# Helpers: attempts indexing (built once)
# ============================================================


def _group_attempts_by_module(plan: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """
    by_mod[module_code] -> [attempt dicts]
    """
    by_mod: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for a in plan.get("exam_attempts") or []:
        if not isinstance(a, dict):
            continue
        code = (a.get("module_code") or "").strip()
        if code:
            by_mod[code].append(a)
    return by_mod


def _compute_attempt_counts_by_module(
    plan: Dict[str, Any],
) -> Dict[str, Dict[str, int]]:
    """
    counts_by_mod[module_code]["written"/"oral"] = number of counted attempts.

    Count only statuses relevant for attempt consumption.
    Assumes normalize_plan already converted kind/status to canonical values:
      kind: "written"|"oral"|...
      status: "passed"|"failed"|"missed_deadline"|"no_show"|...
    """
    counts: Dict[str, Dict[str, int]] = defaultdict(lambda: {"written": 0, "oral": 0})

    for a in plan.get("exam_attempts") or []:
        if not isinstance(a, dict):
            continue
        code = (a.get("module_code") or "").strip()
        if not code:
            continue

        kind = (a.get("kind") or "").lower().strip()
        status = (a.get("status") or "").lower().strip()

        if status not in ("passed", "failed", "missed_deadline", "no_show"):
            continue

        if kind in ("written", "oral"):
            counts[code][kind] += 1

    return counts


def _build_period_index(plan: Dict[str, Any]) -> Dict[str, int]:
    """
    period_idx["2023W"] = 0, etc.
    """
    period_order = plan.get("exam_periods") or []
    if not isinstance(period_order, list):
        period_order = []
    clean = [str(p).strip() for p in period_order if str(p).strip()]
    return {p: i for i, p in enumerate(clean)}


def build_exam_context(plan: Dict[str, Any], ruleset) -> ExamContext:
    modules = plan.get("modules") or []
    mods_by_code = {m.get("module_code"): m for m in modules if m.get("module_code")}

    bucket_anc = _bucket_ancestors_by_key(ruleset.po_version)
    by_bucket_ancestor, by_specialization = _build_scope_indexes(modules, bucket_anc)

    attempts_by_mod = _group_attempts_by_module(plan)
    counts_by_mod = _compute_attempt_counts_by_module(plan)
    period_idx = _build_period_index(plan)

    return ExamContext(
        modules=modules,
        mods_by_code=mods_by_code,
        by_bucket_ancestor=by_bucket_ancestor,
        by_specialization=by_specialization,
        attempts_by_mod=attempts_by_mod,
        counts_by_mod=counts_by_mod,
        period_idx=period_idx,
    )


# ============================================================
# Public entry point
# ============================================================


def evaluate_exam_rules(plan: Dict[str, Any], ruleset) -> List[Dict[str, Any]]:
    """
    Exam rule evaluation stage.
    Backward-compatible: if no exam_attempts are provided, returns [].

    Requires normalize_plan() to provide:
      - plan["modules"] (normalized module rows)
      - plan["exam_attempts"] (normalized attempts)
      - plan["exam_periods"] (optional)
    """
    attempts = plan.get("exam_attempts") or []
    if not attempts:
        return []

    ctx = build_exam_context(plan, ruleset)

    rules = (
        ruleset.exam_rules.filter(is_active=True)
        .select_related("bucket", "bucket__bucket", "specialization")
        .order_by("sort_order", "id")
    )

    out: List[Dict[str, Any]] = []

    for rule in rules:
        scoped_modules = _scoped_modules_for_rule(rule, ctx)

        if rule.kind == ExamRuleKind.MAX_ATTEMPTS:
            logger.debug(f"Evaluating MAX_ATTEMPTS rule {rule.key} on modules {[m.get('module_code') for m in scoped_modules]}")
            out.extend(_eval_max_attempts(rule, scoped_modules, ctx))
            logger.debug(f"Completed MAX_ATTEMPTS rule {rule.key} results: {out[-1:]}")
        elif rule.kind == ExamRuleKind.RETAKE_DEADLINE:
            logger.debug(f"Evaluating RETAKE_DEADLINE rule {rule.key} on modules {[m.get('module_code') for m in scoped_modules]}")
            out.extend(_eval_retake_deadline(rule, scoped_modules, ctx))
            logger.debug(f"Completed RETAKE_DEADLINE rule {rule.key} results: {out[-1:]}")
        # elif rule.kind == ExamRuleKind.MISSED_DEADLINE:
        #     out.extend(_eval_missed_deadline(rule, scoped_modules, ctx))
        # elif rule.kind == ExamRuleKind.ORAL_SUPPLEMENTARY:
        #     out.extend(_eval_oral_supplementary(rule, scoped_modules, ctx))
        elif rule.kind == ExamRuleKind.REPLACEMENT:
            continue
            # out.extend(_eval_replacement(rule, plan, ctx))
        else:
            continue

    return out


# ============================================================
# Rule evaluators
# ============================================================


# ---------------------------------------------------------------------
# Stubs (fast path ready: use ctx.attempts_by_mod + ctx.period_idx etc.)
# ---------------------------------------------------------------------



def _eval_missed_deadline(
    rule: ExamRule, modules: List[Dict[str, Any]], ctx: ExamContext
) -> List[Dict[str, Any]]:
    # Future implementation should use:
    #   ctx.attempts_by_mod[module_code]
    #   ctx.period_idx
    # and potentially emit synthetic "missed_deadline" effect
    return []


def _eval_oral_supplementary(
    rule: ExamRule, modules: List[Dict[str, Any]], ctx: ExamContext
) -> List[Dict[str, Any]]:
    # Future implementation should use:
    #   ctx.attempts_by_mod[module_code]
    # to validate sequences (written fail -> oral allowed conditions)
    return []


def _eval_replacement(
    rule: ExamRule, plan: Dict[str, Any], ctx: ExamContext
) -> List[Dict[str, Any]]:
    # Future implementation will use plan["replacements"] + ctx.mods_by_code + scoping
    return []
