from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from apps.catalog.models import Module, DenyList, Bucket

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------


@dataclass
class SelectorResolver:
    """
    Preloads denylisted module IDs for a given ruleset (program + po_version),
    so selector evaluation can answer `denylist` queries quickly.

    Why this exists:
    - The selector field `denylist` is not a Module column.
    - DenyList is stored in its own table, scoped by program and optionally PO.
    """
    po_version_id: int
    program_id: int
    deny_ids: set[int]

    @classmethod
    def for_ruleset(cls, ruleset) -> "SelectorResolver":
        po_id = ruleset.po_version_id
        program_id = ruleset.po_version.program_id

        deny_qs = (
            DenyList.objects
            .filter(program_id=program_id)
            .filter(po_version_id__in=[None, po_id])
            .values_list("denied_module_id", flat=True)
        )

        return cls(
            po_version_id=po_id,
            program_id=program_id,
            deny_ids=set(deny_qs),
        )

    def is_denied(self, module_id: Optional[int]) -> bool:
        return bool(module_id) and (module_id in self.deny_ids)


def build_module_id_map(plan: dict) -> Dict[str, int]:
    """
    Build map: module_code -> Module.id from DB.

    Used for denylist membership checks.
    """
    codes = [m.get("module_code") for m in plan.get("modules", []) if m.get("module_code")]
    if not codes:
        return {}

    qs = Module.objects.filter(code__in=codes).values_list("code", "id")
    return {code: mid for code, mid in qs}


def build_module_obj_map(plan: dict) -> Dict[str, Module]:
    """
    Build map: module_code -> Module instance from DB.

    Used to resolve selector fields like module.area/module.type/etc when those
    keys are missing from the plan dict.
    """
    codes = [m.get("module_code") for m in plan.get("modules", []) if m.get("module_code")]
    if not codes:
        return {}

    qs = Module.objects.filter(code__in=codes)
    return {m.code: m for m in qs}


def _get_catalog_value(module_dict: dict, field_name: str, *, code_to_module: Dict[str, Module]) -> Any:
    """
    Helper: read Module.<field_name> from catalog DB using module_code.
    Returns None if not available.
    """
    code = module_dict.get("module_code")
    if not code:
        return None
    obj = code_to_module.get(code)
    if not obj:
        return None
    return getattr(obj, field_name, None)


def resolve_field(
    module: dict,
    field: str,
    *,
    resolver: SelectorResolver,
    code_to_id: Dict[str, int],
    code_to_module: Dict[str, Module],
) -> Any:
    """
    Resolve a selector field against a plan module.

    Supported fields
    ----------------
    - module.<field>:
        1) Try module dict first (plan payload)
        2) Fallback to catalog Module model via module_code
    - spec.<field>:
        Reads module["spec"][<field>] if present (future-proofing)
    - denylist:
        True if the module is denied for this program/PO (DenyList table)

    Notes
    -----
    This is the critical bridge that makes selectors flexible:
    the plan can be "thin" (just module_code + bucket + cp),
    and we still can evaluate selectors based on catalog truth.
    """
    field = (field or "").strip()

    if field.startswith("module."):
        name = field.split(".", 1)[1].strip()
        if not name:
            return None

        # Prefer plan payload
        if name in module:
            return module.get(name)

        # Fallback: catalog DB
        return _get_catalog_value(module, name, code_to_module=code_to_module)

    if field.startswith("spec."):
        spec = module.get("spec") or {}
        return spec.get(field.split(".", 1)[1].strip())

    if field == "denylist":
        module_code = module.get("module_code")
        module_id = code_to_id.get(module_code)
        return resolver.is_denied(module_id)

    return None


def _parse_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    s = str(value)
    for sep in (",", ";"):
        if sep in s:
            return [p.strip() for p in s.split(sep) if p.strip()]
    s = s.strip()
    return [s] if s else []


def _parse_between(value: Any) -> Optional[Tuple[float, float]]:
    if value is None:
        return None
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        try:
            return float(value[0]), float(value[1])
        except Exception:
            return None
    parts = _parse_list(value)
    if len(parts) < 2:
        return None
    try:
        return float(parts[0]), float(parts[1])
    except Exception:
        return None


def _coerce_number(x: Any) -> Optional[float]:
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).strip())
    except Exception:
        return None


def _matches_row(
    module: dict,
    row: dict,
    *,
    resolver: SelectorResolver,
    code_to_id: Dict[str, int],
    code_to_module: Dict[str, Module],
) -> bool:
    """Evaluate whether a module satisfies one selector row."""
    field = (row.get("field") or "").strip()
    op = (row.get("op") or "").strip()
    value = row.get("value")

    actual = resolve_field(
        module,
        field,
        resolver=resolver,
        code_to_id=code_to_id,
        code_to_module=code_to_module,
    )

    # Normalize strings (prevents invisible whitespace issues)
    if isinstance(actual, str):
        actual = actual.strip()
    if isinstance(value, str):
        value = value.strip()

    # enum ops
    if op in ("=", "!="):
        return (actual == value) if op == "=" else (actual != value)

    if op in ("in", "not_in"):
        choices = set(x.strip() for x in _parse_list(value))
        ok = str(actual).strip() in choices
        return ok if op == "in" else (not ok)

    # numeric ops
    if op in (">", ">=", "<", "<=", "between"):
        a = _coerce_number(actual)
        if a is None:
            return False

        if op == "between":
            rng = _parse_between(value)
            if not rng:
                return False
            lo, hi = rng
            return lo <= a <= hi

        b = _coerce_number(value)
        if b is None:
            return False

        if op == ">":
            return a > b
        if op == ">=":
            return a >= b
        if op == "<":
            return a < b
        if op == "<=":
            return a <= b

    # bool ops
    if op in ("is", "is_not"):
        want = bool(value)
        got = bool(actual)
        ok = (got is want)
        return ok if op == "is" else (not ok)

    return False


def _apply_selector(
    modules: List[dict],
    selector_rows: List[dict],
    *,
    resolver: SelectorResolver,
    code_to_id: Dict[str, int],
    code_to_module: Dict[str, Module],
) -> List[dict]:
    """
    AND-combine all selector rows:
    module is included only if it matches ALL rows.
    """
    if not selector_rows:
        return modules

    out: List[dict] = []
    for m in modules:
        if all(
            _matches_row(
                m,
                row,
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            )
            for row in selector_rows
        ):
            out.append(m)
    return out


def _resolve_value_field(value_field: str) -> str:
    vf = (value_field or "").strip()
    if not vf:
        return "module.credit_points"
    if "." in vf:
        return vf
    return f"module.{vf}"


def _aggregate(values: List[Any], agg: str) -> Any:
    agg = (agg or "sum").lower()
    nums = [v for v in (_coerce_number(x) for x in values) if v is not None]

    if agg == "count":
        return len(values)
    if agg == "sum":
        return sum(nums)
    if agg == "avg":
        return (sum(nums) / len(nums)) if nums else 0
    if agg == "max":
        return max(nums) if nums else None
    if agg == "min":
        return min(nums) if nums else None

    raise NotImplementedError(f"Unsupported aggregation: {agg!r}")


def compute_selector(plan: dict, metric, *, ruleset) -> Any:
    """
    Compute a selector-based metric:
    filter modules using selector filters, then aggregate a value_field.

    IMPORTANT:
    - Plan modules might not include fields like 'area'/'type'.
      We therefore enrich resolution using catalog Module table.
    """
    metric_code = getattr(metric, "code", None)
    ruleset_id = getattr(ruleset, "id", None)

   
    modules = list(plan.get("modules", []) or [])


    logger.info(
        "compute_selector: start metric=%s ruleset_id=%s modules=%s",
        metric_code,
        ruleset_id,
        len(modules),
    )

    # ------------------------------------------------------------
    # Optional bucket scoping for selector metrics
    #
    # Plan normalization stores the bucket as a key string:
    #   module["bucket"] == "<bucket_key>"
    #
    # If a selector metric has metric.bucket set, we scope the
    # selector to that bucket BEFORE applying selector rows.
    # ------------------------------------------------------------
    bucket_id = getattr(metric, "bucket_id", None)
    bucket = getattr(metric, "bucket", None)
    bucket_key = None
    scoping_requested = bool(bucket_id or bucket)
    if bucket_id:
        
        bucket_key = Bucket.objects.filter(
            id=bucket_id).values_list("key", flat=True).first()
    elif bucket:
        bucket_key = getattr(bucket, "key", None)

    if bucket_key:
        before = len(modules)
        modules = [m for m in modules if (m.get("bucket") == bucket_key)]
        logger.debug(
            "compute_selector: bucket scope applied metric=%s ruleset_id=%s bucket_id=%s bucket_key=%s before=%s after=%s ",
            metric_code,
            ruleset_id,
            bucket_id,
            bucket_key,
            before,
            len(modules),
        )
    if scoping_requested and not bucket_key:
        logger.warning(
            "compute_selector: bucket scope requested but bucket key not resolvable metric=%s ruleset_id=%s bucket_id=%s",
            metric_code,
            ruleset_id,
            bucket_id,
        )

    # --------------------------
    # Build helpers
    # --------------------------
    try:
        resolver = SelectorResolver.for_ruleset(ruleset)
        code_to_id = build_module_id_map(plan)
        code_to_module = build_module_obj_map(plan)
    except Exception:
        logger.exception(
            "compute_selector: resolver setup failed metric=%s ruleset_id=%s",
            metric_code,
            ruleset_id,
        )
        raise

    logger.debug(
        "compute_selector: helpers built metric=%s ruleset_id=%s",
        metric_code,
        ruleset_id,
    )

    # --------------------------
    # Extract selector filters
    # --------------------------
    raw = (
        getattr(metric, "selector_rows_jsonb", None)
        or getattr(metric, "selector_jsonb", None)
        or getattr(metric, "selector_filters", None)
        or {}
    )

    filters = []
    if isinstance(raw, dict):
        filters = raw.get("filters") or []
    elif isinstance(raw, list):
        filters = raw

    norm_rows: List[dict] = []
    for r in filters:
        if isinstance(r, dict):
            norm_rows.append(
                {
                    "field": r.get("field"),
                    "op": r.get("op"),
                    "value": r.get("value"),
                }
            )

    logger.debug(
        "compute_selector: selector normalized metric=%s rows=%s",
        metric_code,
        len(norm_rows),
    )

    # --------------------------
    # Apply selector
    # --------------------------
    try:
        filtered = _apply_selector(
            modules,
            norm_rows,
            resolver=resolver,
            code_to_id=code_to_id,
            code_to_module=code_to_module,
        )
    except Exception:
        logger.exception(
            "compute_selector: selector application failed metric=%s ruleset_id=%s",
            metric_code,
            ruleset_id,
        )
        raise

    logger.debug(
        "compute_selector: selector applied metric=%s matched_modules=%s",
        metric_code,
        len(filtered),
    )

    # --------------------------
    # Resolve values
    # --------------------------
    vf = _resolve_value_field(getattr(metric, "value_field", None) or "credit_points")

    values = []
    for m in filtered:
        try:
            v = resolve_field(
                m,
                vf,
                resolver=resolver,
                code_to_id=code_to_id,
                code_to_module=code_to_module,
            )
            values.append(v)
        except Exception:
            logger.exception(
                "compute_selector: value resolution failed metric=%s module=%s field=%s",
                metric_code,
                m.get("module_code"),
                vf,
            )
            raise

    logger.debug(
        "compute_selector: values resolved metric=%s count=%s field=%s",
        metric_code,
        len(values),
        vf,
    )

    # --------------------------
    # Optional distinct
    # --------------------------
    if bool(getattr(metric, "distinct", False)):
        seen = []
        for v in values:
            if v not in seen:
                seen.append(v)
        values = seen

        logger.debug(
            "compute_selector: distinct applied metric=%s distinct_values=%s",
            metric_code,
            len(values),
        )

    # --------------------------
    # Aggregate
    # --------------------------
    agg = getattr(metric, "aggregation", None) or "sum"

    try:
        result = _aggregate(values, agg)
    except Exception:
        logger.exception(
            "compute_selector: aggregation failed metric=%s agg=%s",
            metric_code,
            agg,
        )
        raise

    logger.debug(
        "compute_selector: aggregated metric=%s agg=%s result=%s",
        metric_code,
        agg,
        result,
    )

    # --------------------------
    # Optional rounding
    # --------------------------
    round_to = getattr(metric, "round_to", None)
    if round_to is not None and isinstance(result, (int, float)):
        try:
            result = round(result, int(round_to))
        except Exception:
            logger.debug(
                "compute_selector: rounding failed metric=%s round_to=%s",
                metric_code,
                round_to,
            )

    logger.info(
        "compute_selector: done metric=%s final_result=%s",
        metric_code,
        result,
    )

    return result

