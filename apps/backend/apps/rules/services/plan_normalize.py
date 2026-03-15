from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple
from apps.student.models import StudentBucketModule
from apps.catalog.models import (
    Module,
    SpecModule,
    ModuleBucket,
    PoBucket,
    PoBucketPurpose,
)

from apps.student.models import CustomModule

# -----------------------------
# Logging setup
# -----------------------------
import logging
from time import perf_counter

logger = logging.getLogger(__name__)
# -----------------------------


def _norm_attempt_kind(raw: str) -> str:
    """
    Accept both:
      - 'written'/'oral'/'supplementary'
      - 'WRITTEN'/'ORAL'/'SUPPLEMENTARY'
      - some aliases
    """
    s = (raw or "").strip()
    if not s:
        return "other"
    u = s.upper()

    if u in ("WRITTEN", "KLAUSUR", "WRITTEN_EXAM"):
        return "written"
    if u in ("ORAL", "MUENDLICH", "ORAL_EXAM"):
        return "oral"
    if u in (
        "SUPPLEMENTARY",
        "SUPPLEMENTARY_ORAL",
        "NACHPRUEFUNG",
        "ORAL_SUPPLEMENTARY",
    ):
        return "supplementary"

    # already normalized?
    l = s.lower()
    if l in ("written", "oral", "supplementary", "other"):
        return l

    return "other"


def _norm_attempt_status(raw: str) -> str:
    s = (raw or "").strip().lower()
    if not s:
        return "unknown"
    # keep a small stable set
    if s in ("passed", "fail", "failed", "nicht_bestanden"):
        return "failed" if s != "passed" else "passed"
    if s in ("no_show", "missed", "missed_deadline", "deadline_missed"):
        return "missed_deadline"
    if s in ("withdrawn", "abgemeldet"):
        return "withdrawn"
    return s


def resolve_module_bucket_keys(
    *,
    unique_codes: List[str],
    bucket_keys: List[str],
    ruleset,
    extra_bucket_placements: Optional[Dict[str, str]] = None,
) -> Dict[str, Tuple[Optional[str], Optional[str]]]:
    """
    Returns mapping:
      module_code -> (bucket_key, parent_bucket_key)

    Works even if `bucket_keys` only contains parent keys by:
      1) Expanding bucket_keys to include all child buckets in the PoBucket tree (PO-specific)
      2) Matching ModuleBucket placements using expanded keys
      3) Returning the matched bucket + its PO parent bucket key (if any)

    Specialization for student-specific placements:
      - extra_bucket_placements: {module_code -> bucket_key}
        These are student-specific overrides (e.g. chosen specialization modules).
    """
    ruleset_id = getattr(ruleset, "id", None)
    po_version = getattr(ruleset, "po_version", None)

    extra_bucket_placements = extra_bucket_placements or {}

    if not unique_codes:
        logger.debug("bucket_resolve: no modules to resolve ruleset_id=%s", ruleset_id)
        return {}

    bucket_keys = [str(k).strip() for k in (bucket_keys or []) if str(k).strip()]
    bucket_keys_set: Set[str] = set(bucket_keys)

    if not bucket_keys_set:
        logger.debug(
            "bucket_resolve: no bucket_keys provided ruleset_id=%s", ruleset_id
        )
        # No filtering requested -> return (None, None) for all codes
        return {code: (None, None) for code in unique_codes}

    # -----------------------------
    # 1) Build PO hierarchy maps
    # -----------------------------

    child_to_parent: Dict[str, Optional[str]] = {}
    parent_to_children: Dict[str, Set[str]] = defaultdict(set)

    try:
        po_rows = (
            PoBucket.objects.filter(po_version=po_version)
            .select_related("bucket", "parent__bucket")
            .values_list("bucket__key", "parent__bucket__key")
        )
    except Exception:
        logger.exception(
            "bucket_resolve: PoBucket lookup failed ruleset_id=%s", ruleset_id
        )
        raise

    for child_key, parent_key in po_rows:
        child_to_parent[child_key] = parent_key
        if parent_key:
            parent_to_children[parent_key].add(child_key)

    # Expand allowed keys: include children of any provided parent key
    allowed_bucket_keys: Set[str] = set(bucket_keys_set)
    for key in bucket_keys_set:
        allowed_bucket_keys |= parent_to_children.get(key, set())

    # Now ensure forced bucket keys are also considered "allowed"
    for forced_bucket in extra_bucket_placements.values():
        if forced_bucket:
            allowed_bucket_keys.add(str(forced_bucket).strip())

    logger.debug(
        "bucket_resolve: expanded bucket keys ruleset_id=%s input=%s expanded=%s",
        ruleset_id,
        len(bucket_keys_set),
        len(allowed_bucket_keys),
    )

    # -----------------------------
    # 2) Fetch module placements
    # -----------------------------
    # module_code -> [bucket_key candidates]
    candidates: Dict[str, List[str]] = defaultdict(list)

    try:
        rows = ModuleBucket.objects.filter(
            module__code__in=unique_codes, bucket__key__in=allowed_bucket_keys
        ).values_list("module__code", "bucket__key")
    except Exception:
        logger.exception(
            "bucket_resolve: ModuleBucket lookup failed ruleset_id=%s", ruleset_id
        )
        raise

    for mod_code, b_key in rows:
        candidates[mod_code].append(b_key)

    # Merge student overrides
    for mod_code, forced_bucket_key in extra_bucket_placements.items():
        mod_code = (mod_code or "").strip()
        forced_bucket_key = (forced_bucket_key or "").strip()
        if not mod_code or not forced_bucket_key:
            continue
        candidates[mod_code].append(forced_bucket_key)

    logger.debug(
        "bucket_resolve: placements loaded ruleset_id=%s modules=%s matched_modules=%s",
        ruleset_id,
        len(unique_codes),
        len(candidates),
    )

    # -----------------------------
    # 3) Pick best match per module
    # -----------------------------
    # Priority rule:
    #   - If a module is directly in a bucket key the user provided, prefer that.
    #   - Otherwise (parent-only input), pick a deterministic child match.
    result: Dict[str, Tuple[Optional[str], Optional[str]]] = {}

    for code in unique_codes:
        opts = candidates.get(code) or []
        if not opts:
            result[code] = (None, None)
            continue

        forced = extra_bucket_placements.get(code)
        if forced and forced in opts:
            best_bucket_key = forced
        else:
            best_bucket_key = sorted(
                opts, key=lambda k: (0 if k in bucket_keys_set else 1, k)
            )[0]

        parent_bucket_key = child_to_parent.get(best_bucket_key)
        result[code] = (best_bucket_key, parent_bucket_key)

    return result


def normalize_plan(
    plan: dict,
    *,
    ruleset,
    extra_bucket_placements: Optional[Dict[str, str]] = None,
    extra_custom_modules: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Normalize plan according to the NEW schema:
      - buckets: List[str]
      - modules: List[str]
      - exam_attempts: List[ExamAttemptIn]
      - exam_periods: List[str]
    """
    ruleset_id = getattr(ruleset, "id", None)
    

    # --------------------------
    # 1) Extract raw inputs
    # --------------------------
    buckets_raw = plan.get("buckets") or []
    modules_raw = plan.get("modules") or []

    if not isinstance(buckets_raw, list):
        buckets_raw = []
    if not isinstance(modules_raw, list):
        modules_raw = []

    bucket_keys = [str(b).strip() for b in buckets_raw if str(b).strip()]
    module_codes = [str(m).strip() for m in modules_raw if str(m).strip()]

    logger.debug(
        "normalize_plan: start ruleset_id=%s buckets=%s modules_count=%s",
        ruleset_id,
        bucket_keys,
        len(module_codes),
    )

    # Deduplicate module codes early
    unique_codes = sorted(set(module_codes))
    bucket_keys = sorted(set(bucket_keys))

    logger.debug(
        "normalize_plan: normalized input ruleset_id=%s unique_modules=%s bucket_keys=%s",
        ruleset_id,
        len(unique_codes),
        len(bucket_keys),
    )

    # --------------------------
    # 2) Catalog module lookup
    # --------------------------
    code_to_obj: Dict[str, Module] = {}
    if unique_codes:
        try:
            qs = Module.objects.filter(code__in=unique_codes)
            code_to_obj = {obj.code: obj for obj in qs}
        except Exception:
            logger.exception(
                "normalize_plan: Module catalog lookup failed ruleset_id=%s",
                ruleset_id,
            )
            raise

    logger.debug(
        "normalize_plan: catalog lookup ruleset_id=%s found=%s missing=%s",
        ruleset_id,
        len(code_to_obj),
        len(unique_codes) - len(code_to_obj),
    )

    # ---------------------------------
    # 3) SpecModule enrichment (M2M)
    # ---------------------------------
    spec_links_by_code: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    if unique_codes:
        try:
            spec_qs = SpecModule.objects.select_related(
                "specialization", "module"
            ).filter(module__code__in=unique_codes)
            for link in spec_qs:
                spec_links_by_code[link.module.code].append(
                    {
                        "key": link.specialization.key,
                        "allowed_in": link.allowed_in,
                        "kind": link.kind,
                    }
                )
        except Exception:
            logger.exception(
                "normalize_plan: SpecModule lookup failed ruleset_id=%s",
                ruleset_id,
            )
            raise

    logger.debug(
        "normalize_plan: spec enrichment ruleset_id=%s linked_modules=%s",
        ruleset_id,
        len(spec_links_by_code),
    )

    # --------------------------
    # 4) Build normalized modules
    # --------------------------
    out_modules: List[Dict[str, Any]] = []
    bucket_map = resolve_module_bucket_keys(
        unique_codes=unique_codes,
        bucket_keys=bucket_keys,
        ruleset=ruleset,
        extra_bucket_placements=extra_bucket_placements,
    )

    for code in unique_codes:
        obj = code_to_obj.get(code)
        bucket_key, parent_bucket_key = bucket_map.get(code, (None, None))
        row: Dict[str, Any] = {
            "module_code": code,
            "bucket": bucket_key,
            "parent_bucket": parent_bucket_key,
            "catalog_found": (obj is not None),
        }

        if obj is not None:
            row.update(
                {
                    "credit_points": getattr(obj, "credit_points", None),
                    "area": getattr(obj, "area", None),
                    "type": getattr(obj, "type", None),
                    "status": getattr(obj, "status", None),
                    "offered_in": getattr(obj, "offered_in", None),
                    "language": getattr(obj, "language", None),
                    "exams_mode": getattr(obj, "exams_mode", None),
                }
            )

        links = spec_links_by_code.get(code, [])
        row["specializations"] = sorted({x["key"] for x in links})
        row["spec_links"] = links

        out_modules.append(row)

    # --------------------------
    # 4b) Append extra custom modules (NEW)
    # --------------------------
    extra_custom_modules = extra_custom_modules or []

    for cm in extra_custom_modules:
        code = (cm.get("code") or "").strip()
        lp = cm.get("credit_points")
        bucket_key = (cm.get("bucket_key") or "").strip()

        if not code or not bucket_key:
            continue

        try:
            lp = int(lp)
        except Exception:
            lp = 0
        if lp <= 0:
            continue

        out_modules.append(
            {
                "module_code": f"CUST:{code}",  
                "bucket": bucket_key,
                "parent_bucket": None,
                "catalog_found": False,
                "credit_points": lp,
                "area": cm.get("area") or "CUSTOM",
                "type": cm.get("type") or "CUSTOM",
                "status": "custom",
                "offered_in": None,
                "language": None,
                "exams_mode": None,
                "specializations": [],
                "spec_links": [],
            }
        )

    logger.debug(
        "normalize_plan: modules built ruleset_id=%s out_modules=%s",
        ruleset_id,
        len(out_modules),
    )
    # --------------------------
    # 5) Exam attempt normalization
    # --------------------------
    out_attempts: List[Dict[str, Any]] = []

    for a in plan.get("exam_attempts") or []:
        if hasattr(a, "dict"):
            a = a.dict()
        if not isinstance(a, dict):
            continue

        code = (a.get("module_code") or "").strip()
        if not code:
            continue

        exam_period = (a.get("exam_period") or "").strip() or None

        out_attempts.append(
            {
                "module_code": code,
                "kind": _norm_attempt_kind(a.get("kind")),
                "status": _norm_attempt_status(a.get("status")),
                "exam_period": exam_period,
                "grade": a.get("grade"),
                "attempt_no": a.get("attempt_no"),
            }
        )

    logger.debug(
        "normalize_plan: exam attempts normalized ruleset_id=%s attempts=%s",
        ruleset_id,
        len(out_attempts),
    )

    # --------------------------
    # 6) Exam periods
    # --------------------------
    out_periods = plan.get("exam_periods") or []
    if not isinstance(out_periods, list):
        out_periods = []
    out_periods = [str(p).strip() for p in out_periods if str(p).strip()]

    logger.debug(
        "normalize_plan: exam periods normalized ruleset_id=%s periods=%s",
        ruleset_id,
        len(out_periods),
    )

    return {
        "modules": out_modules,
        "exam_attempts": out_attempts,
        "exam_periods": out_periods,
    }


# ----------------------------------------------------------------------
# NEW: student-specific bucket placements for normalization
# ----------------------------------------------------------------------


def build_student_bucket_placements(*, student_profile, ruleset) -> Dict[str, str]:
    """
    Returns: { module_code -> bucket_key }

    These overrides are merged into resolve_module_bucket_keys() so that
    bucket-based metrics (like Bucket LP Sum) can "see" student selections.

    Assumptions:
      - You created ONE PoBucket per POVersion with purpose='SPEC_SELECTION'
        (and bucket_type='VERT' typically).
      - StudentBucketModule stores chosen modules for that PoBucket.
    """
    if not student_profile:
        return {}

    po_version = getattr(ruleset, "po_version", None)
    if not po_version:
        return {}

    # Find all PoBuckets for selection placements
    purpose = ["SPEC_SELECTION", "SUPP_SELECTION"]
    bucket_type = ["VERT", "ERG"]
    spec_pbs = (
        PoBucket.objects.filter(
            po_version=po_version,
            bucket_type__in=bucket_type,
            purpose__in=purpose,
        )
        .select_related("bucket")
    )

    if not spec_pbs.exists():
        return {}

    bucket_key_by_id = {
        pb.id: pb.bucket.key
        for pb in spec_pbs
        if pb.bucket_id and pb.bucket
    }
    if not bucket_key_by_id:
        return {}

    rows = (
        StudentBucketModule.objects.filter(
            student=student_profile, po_bucket_id__in=list(bucket_key_by_id.keys())
        )
        .select_related("module", "po_bucket")
        .values_list("module__code", "po_bucket_id")
    )
    res = {code: bucket_key_by_id.get(pb_id) for code, pb_id in rows if code}

    return res


# ----------------------------------------------------------------------
# Build student custom modules
# ----------------------------------------------------------------------


def _build_extra_custom_modules(student_profile, ruleset):
    if not student_profile:
        return []

    pb = (
        PoBucket.objects.filter(
            po_version=ruleset.po_version, purpose=PoBucketPurpose.SUPP_SELECTION
        )
        .select_related("bucket")
        .first()
    )
    if not pb:
        return []

    bucket_key = pb.bucket.key

    rows = CustomModule.objects.filter(
        student=student_profile,
        bucket_hint=PoBucketPurpose.SUPP_SELECTION,  # convention: store purpose in hint
    ).values("code", "title", "credit_points", "bucket_hint", "module_type")

    out = []
    for r in rows:
        code = (r.get("code") or "").strip()
        lp = int(r.get("credit_points") or 0)
        if not code or lp <= 0:
            continue
        out.append(
            {
                "code": code,
                "credit_points": lp,
                "bucket_key": bucket_key,
                "title": r.get("title") or "",
                "area": "CUSTOM",  # optional hint
                "type": r.get("module_type") or "CUSTOM",
            }
        )
    return out
