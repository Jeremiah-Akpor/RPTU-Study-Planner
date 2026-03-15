"""Helpers for computing bucket-based module metrics."""

from typing import Any, Callable, Dict, Optional

# -----------------------------
# Logging setup
# -----------------------------
import logging
from time import perf_counter

logger = logging.getLogger(__name__)
# -----------------------------


def _coerce_number(x: Any) -> float:
    """
    Coerce x to float, treating None/invalid as 0.0.
    Bucket metrics should not explode on messy data.
    """
    if x is None:
        return 0.0
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).strip())
    except Exception:
        return 0.0


def _resolve_value_field(value_field: str) -> str:
    """
    Accept both 'credit_points' and 'module.credit_points' style configs,
    but always return the module-dict key to look up.
    """
    vf = (value_field or "").strip()
    if not vf:
        return "credit_points"
    if vf.startswith("module."):
        return vf.split(".", 1)[1]  # 'module.credit_points' -> 'credit_points'
    return vf



def compute_bucket_lp_sum(plan: dict, metric) -> float:
    """
    Sum a numeric module field over all normalized plan modules belonging to one bucket key.

    With the NEW normalized plan shape, each module row can have:
      - bucket: actual bucket key where the module is placed (child bucket)
      - parent_bucket: parent bucket key (if applicable)

    Rule:
      - If metric bucket key is a parent bucket, include modules in ALL its child buckets
        => m["parent_bucket"] == metric_bucket_key
      - Also include direct matches just in case (bucket == metric_bucket_key)
    """
    metric_code = getattr(metric, "code", None)
    bucket_key = None

    # Your metric seems to store: metric.bucket -> PoBucket; then PoBucket.bucket -> Bucket; then Bucket.key
    if getattr(metric, "bucket", None) and getattr(metric.bucket, "bucket", None):
        bucket_key = getattr(metric.bucket.bucket, "key", None)

    value_field = _resolve_value_field(getattr(metric, "value_field", None) or "credit_points")

    logger.info(
        "compute_bucket_lp_sum: start metric=%s bucket_key=%s value_field=%s",
        metric_code,
        bucket_key,
        value_field,
    )

    if not bucket_key:
        logger.debug("compute_bucket_lp_sum: no bucket_key metric=%s -> total=0", metric_code)
        return 0.0

    total = 0.0
    matched = 0

    for module in plan.get("modules") or []:
        if not isinstance(module, dict):
            continue

        m_bucket = module.get("bucket")
        m_parent = module.get("parent_bucket")

        # Key change: match either direct bucket OR parent bucket
        if m_bucket != bucket_key and m_parent != bucket_key:
            continue
        
        # It's a match; add the field value
        val = _coerce_number(module.get(value_field))
        total += val
        matched += 1

        logger.debug(
            "compute_bucket_lp_sum: match metric=%s module=%s val=%s running_total=%s",
            metric_code,

            module.get("module_code"),
            val,
            total,
        )

    round_to = getattr(metric, "round_to", None)
    if round_to is not None:
        try:
            total = round(total, int(round_to))
        except Exception:
            logger.debug("compute_bucket_lp_sum: rounding failed metric=%s round_to=%s", metric_code, round_to)

    logger.info(
        "compute_bucket_lp_sum: done metric=%s bucket_key=%s matched=%s total=%s",
        metric_code,
        bucket_key,
        matched,
        total,
    )

    return total
