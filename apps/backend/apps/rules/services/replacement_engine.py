# apps/backend/apps/rules/services/replacement_engine.py
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from django.db.models import Q

from apps.catalog.models import (
    Bucket,
    BucketType,
    DenyList,
    Module,
    ModuleBucket,
    PoBucket,
    PoBucketPurpose,
    SpecModule,
    Specialization,
)
from apps.catalog.models.specialization import POSpecializationOption
from apps.rules.models import PoRuleSet
from apps.rules.models.exam_rule import ExamRuleKind, ExamRule
from apps.rules.admin_forms import normalize_exam_params
from apps.core.methods import _get_active_ruleset

#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------



# bucket types you decided to allow for replacement rules
REPLACEABLE_BUCKET_TYPES = {"VERT", "ERG"}



def _module_exists(code: str) -> bool:
    return Module.objects.filter(code=code).exists()


def _supplementary_allowed_codes(*, po_version, specialization: Specialization) -> Set[str]:
    # (A) Modules from ERG curriculum buckets in this PO
    erg_bucket_keys = set(
        PoBucket.objects.filter(
            po_version=po_version,
            bucket_type=BucketType.ERG,
        )
        .select_related("bucket")
        .values_list("bucket__key", flat=True)
    )
    allowed_from_erg = set(
        ModuleBucket.objects.filter(bucket__key__in=erg_bucket_keys).values_list(
            "module__code", flat=True
        )
    )

    # (B) Modules from OTHER specializations (allowed in this PO, excluding chosen one)
    other_specs = (
        POSpecializationOption.objects.filter(po_version=po_version)
        .exclude(specialization=specialization)
        .select_related("specialization")
    )
    other_spec_ids = list(other_specs.values_list("specialization_id", flat=True))
    allowed_from_other_specs = set(
        SpecModule.objects.filter(specialization_id__in=other_spec_ids).values_list(
            "module__code", flat=True
        )
    )

    allowed_codes = allowed_from_erg | allowed_from_other_specs
    if not allowed_codes:
        return set()

    denied = set(
        DenyList.objects.filter(program=po_version.program)
        .filter(po_version_id__in=[None, po_version.id])
        .filter(denied_module__code__in=allowed_codes)
        .values_list("denied_module__code", flat=True)
    )
    allowed_codes -= denied
    return allowed_codes


def _candidate_pobuckets_for_module(
    *,
    po_version,
    module_code: str,
    specialization: Optional[Specialization] = None,
) -> List[PoBucket]:
    """
    Derive all PoBuckets (in this PO) that contain the module (via Bucket.modules m2m).
    Only returns replaceable bucket types (VERT/ERG) because REPLACEMENT shouldn’t apply to CORE/THESIS.
    """
    candidates: List[PoBucket] = []

    # Buckets where the module appears (global Bucket relation via ModuleBucket)
    bucket_ids = ModuleBucket.objects.filter(module__code=module_code).values_list(
        "bucket_id", flat=True
    )
    candidates.extend(
        PoBucket.objects.select_related("bucket")
        .filter(
            po_version=po_version,
            bucket_id__in=bucket_ids,
            bucket_type__in=REPLACEABLE_BUCKET_TYPES,
        )
        .order_by("bucket__key")
    )

    if specialization:
        allowed = SpecModule.objects.filter(
            specialization=specialization,
            module__code=module_code,
            allowed_in__in=["VERT", "BOTH"],
        ).exists()
        if allowed and POSpecializationOption.objects.filter(
            po_version=po_version, specialization=specialization
        ).exists():
            candidates.extend(
                PoBucket.objects.select_related("bucket")
                .filter(
                    po_version=po_version,
                    purpose=PoBucketPurpose.SPEC_SELECTION,
                    bucket_type=BucketType.VERT,
                )
                .order_by("bucket__key")
            )

        supp_allowed = _supplementary_allowed_codes(
            po_version=po_version, specialization=specialization
        )
        if module_code in supp_allowed:
            candidates.extend(
                PoBucket.objects.select_related("bucket")
                .filter(
                    po_version=po_version,
                    purpose=PoBucketPurpose.SUPP_SELECTION,
                    bucket_type=BucketType.ERG,
                )
                .order_by("bucket__key")
            )

    unique: Dict[int, PoBucket] = {}
    for pb in candidates:
        unique[pb.id] = pb
    return list(unique.values())


def _mode(from_pb: PoBucket, to_pb: PoBucket) -> str:
    return f"{from_pb.bucket_type}_TO_{to_pb.bucket_type}"

def validate_replacement_change(
    *,
    po_version,
    from_module_code: str,
    to_module_code: str,
    specialization: Optional[Specialization] = None,
) -> Dict[str, Any]:
    po_code = getattr(po_version, "code", None)
    from_code = (from_module_code or "").strip()
    to_code = (to_module_code or "").strip()

    logger.debug(
        "replacement_change: start po_code=%s from=%s to=%s",
        po_code,
        from_code,
        to_code,
    )

    violations: List[Dict[str, Any]] = []

    # --------------------------
    # Basic input validation
    # --------------------------
    if not from_code or not to_code:
        logger.warning(
            "replacement_change: missing fields po_code=%s from=%s to=%s",
            po_code,
            from_code,
            to_code,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.missing_fields",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "from_module_code and to_module_code are required.",
                    "context": {"from_module_code": from_code, "to_module_code": to_code},
                }
            ],
            "derived": {},
            "mode": None,
        }

    if from_code == to_code:
        logger.warning(
            "replacement_change: same module used po_code=%s module=%s",
            po_code,
            from_code,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.same_module",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "Source and target module cannot be the same.",
                    "context": {"module_code": from_code},
                }
            ],
            "derived": {},
            "mode": None,
        }

    # --------------------------
    # Catalog existence checks
    # --------------------------
    if not _module_exists(from_code):
        logger.debug(
            "replacement_change: source module not found in catalog po_code=%s module=%s",
            po_code,
            from_code,
        )
        violations.append(
            {
                "key": "exam.replacement.from_module_not_found",
                "kind": "REPLACEMENT",
                "severity": "error",
                "passed": False,
                "message": f"Module '{from_code}' was not found in the catalog.",
                "context": {"from_module_code": from_code},
            }
        )

    if not _module_exists(to_code):
        logger.debug(
            "replacement_change: target module not found in catalog po_code=%s module=%s",
            po_code,
            to_code,
        )
        violations.append(
            {
                "key": "exam.replacement.to_module_not_found",
                "kind": "REPLACEMENT",
                "severity": "error",
                "passed": False,
                "message": f"Module '{to_code}' was not found in the catalog.",
                "context": {"to_module_code": to_code},
            }
        )

    if violations:
        logger.warning(
            "replacement_change: catalog validation failed po_code=%s violations=%s",
            po_code,
            len(violations),
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": violations,
            "derived": {},
            "mode": None,
        }

    # --------------------------
    # Active ruleset
    # --------------------------
    ruleset = _get_active_ruleset(po_version=po_version)
    if not ruleset:
        logger.warning(
            "replacement_change: no active ruleset po_code=%s",
            po_code,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.no_ruleset",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "No active ruleset found for this PO.",
                    "context": {"po_code": po_version.code},
                }
            ],
            "derived": {},
            "mode": None,
        }

    logger.debug(
        "replacement_change: ruleset loaded po_code=%s ruleset_id=%s",
        po_code,
        ruleset.id,
    )

    # --------------------------
    # Candidate buckets
    # --------------------------
    from_candidates = _candidate_pobuckets_for_module(
        po_version=po_version,
        module_code=from_code,
        specialization=specialization,
    )
    to_candidates = _candidate_pobuckets_for_module(
        po_version=po_version,
        module_code=to_code,
        specialization=specialization,
    )
    from_list = [pb.bucket.key for pb in from_candidates]
    to_list = [pb.bucket.key for pb in to_candidates]

    logger.debug(
        "replacement_change: bucket candidates po_code=%s from=%s to=%s",
        po_code,
        from_list,
        to_list,
    )

    if not from_candidates:
        logger.warning(
            "replacement_change: no from-bucket candidates po_code=%s module=%s",
            po_code,
            from_code,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.from_bucket_unknown",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "Source module is not placed in any replaceable bucket for this PO.",
                    "context": {"from_module_code": from_code},
                }
            ],
            "derived": {},
            "mode": None,
        }

    if not to_candidates:
        logger.warning(
            "replacement_change: no to-bucket candidates po_code=%s module=%s",
            po_code,
            to_code,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.to_bucket_unknown",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "Target module is not placed in any replaceable bucket for this PO.",
                    "context": {"to_module_code": to_code},
                }
            ],
            "derived": {},
            "mode": None,
        }

    # --------------------------
    # Load replacement rules
    # --------------------------
    try:
        rules = list(
            ruleset.exam_rules.filter(
                is_active=True, kind=ExamRuleKind.REPLACEMENT
            )
            .select_related(
                "replacement_from_bucket__bucket",
                "replacement_to_bucket__bucket",
            )
            .order_by("sort_order", "id")
        )
    except Exception:
        logger.exception(
            "replacement_change: failed to load replacement rules po_code=%s ruleset_id=%s",
            po_code,
            ruleset.id,
        )
        raise

    logger.debug(
        "replacement_change: replacement rules loaded ruleset_id=%s count=%s",
        ruleset.id,
        len(rules),
    )

    if not rules:
        logger.warning(
            "replacement_change: no active replacement rules ruleset_id=%s",
            ruleset.id,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.no_rules",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "No active replacement rules are configured for this PO ruleset.",
                    "context": {"ruleset_id": ruleset.id},
                }
            ],
            "derived": {},
            "mode": None,
        }

    # --------------------------
    # Match rules
    # --------------------------
    from_ids = {pb.id for pb in from_candidates}
    to_ids = {pb.id for pb in to_candidates}

    matches: List[Tuple[Any, Any, Any]] = []

    for r in rules:
        fb = getattr(r, "replacement_from_bucket", None)
        tb = getattr(r, "replacement_to_bucket", None)
        if fb and tb and fb.id in from_ids and tb.id in to_ids:
            matches.append((r, fb, tb))

    logger.debug(
        "replacement_change: rule matching po_code=%s matches=%s",
        po_code,
        len(matches),
    )

    if not matches:
        logger.warning(
            "replacement_change: no matching replacement rule po_code=%s from=%s to=%s",
            po_code,
            from_code,
            to_code,
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.not_allowed",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "This replacement is not allowed by any active replacement rule.",
                    "context": {
                        "from_module_code": from_code,
                        "to_module_code": to_code,
                        "from_candidates": [pb.bucket.key for pb in from_candidates],
                        "to_candidates": [pb.bucket.key for pb in to_candidates],
                    },
                }
            ],
            "derived": {},
            "mode": None,
        }

    if len(matches) > 1:
        logger.warning(
            "replacement_change: ambiguous replacement po_code=%s matches=%s",
            po_code,
            len(matches),
        )
        return {
            "ok": False,
            "status": "fail",
            "violations": [
                {
                    "key": "exam.replacement.ambiguous",
                    "kind": "REPLACEMENT",
                    "severity": "error",
                    "passed": False,
                    "message": "Replacement is ambiguous: multiple replacement rules match. Please refine the admin rules.",
                    "context": {
                        "matches": [
                            {
                                "rule_key": r.key,
                                "from_bucket": fb.bucket.key,
                                "to_bucket": tb.bucket.key,
                            }
                            for (r, fb, tb) in matches
                        ]
                    },
                }
            ],
            "derived": {},
            "mode": None,
        }

    # --------------------------
    # Final rule enforcement
    # --------------------------
    rule, from_pb, to_pb = matches[0]
    params = normalize_exam_params(rule.kind, rule.params_jsonb or {})
    transfer_exam_state = bool(params.get("transfer_exam_state"))
    irreversible = bool(params.get("irreversible"))


    mode = _mode(from_pb, to_pb)

    logger.debug(
        "replacement_change: allowed po_code=%s rule=%s mode=%s",
        po_code,
        rule.key,
        mode,
    )

    return {
        "ok": True,
        "status": "pass",
        "mode": mode,
        "derived": {
            "ruleset_id": ruleset.id,
            "rule_key": rule.key,
            "from_bucket_key": from_pb.bucket.key,
            "to_bucket_key": to_pb.bucket.key,
            "from_bucket_type": from_pb.bucket_type,
            "to_bucket_type": to_pb.bucket_type,
            "transfer_exam_state": transfer_exam_state,
            "irreversible": irreversible,
            "params": params,
        },
        "violations": [],
    }


__all__ = ["validate_replacement_change"]
