from ninja import Router
from ninja.errors import HttpError
from urllib3 import request

from apps.rules.services import validate_plan
from .schemas import ValidateRequest, ValidateResponse
from apps.core.methods import _get_active_ruleset
from typing import Any, Dict, Optional
from apps.student.models import  _build_student_plan_response
#-----------------------------
# Logging setup
#-----------------------------
import logging
from time import perf_counter
logger = logging.getLogger(__name__) 
#-----------------------------




router = Router()
#-----------------------------
# Helper functions
#-----------------------------

def _validate_plan_core(
    *,
    request,
    po_code: str,
    plan_dict: Dict[str, Any],
    student_profile=None,
    enforce_total_cp: bool = False,
) -> Dict[str, Any]:
    """
    Shared core logic for validating a plan. Returns dict matching ValidateResponse.
    """
    t0 = perf_counter()

    po_code = (po_code or "").strip()
    logger.info("validate_plan: request received po_code=%s", po_code)

    ruleset = _get_active_ruleset(po_code=po_code)
    if not ruleset:
        logger.warning("validate_plan: active ruleset not found po_code=%s", po_code)
        raise HttpError(404, f"Active ruleset for PO Version {po_code} not found")

    modules_count = None
    try:
        modules = plan_dict.get("modules") or plan_dict.get("plan", {}).get("modules")
        if isinstance(modules, list):
            modules_count = len(modules)
    except Exception:
        modules_count = None

    logger.debug(
        "validate_plan: plan prepared po_code=%s ruleset_id=%s modules_count=%s",
        po_code,
        ruleset.id,
        modules_count,
    )

    try:
        result = validate_plan(
            plan_dict,
            ruleset,
            student_profile=student_profile,
            enforce_total_cp=enforce_total_cp,
        )
    except Exception:
        logger.exception(
            "validate_plan: validation crashed po_code=%s ruleset_id=%s",
            po_code,
            ruleset.id,
        )
        raise HttpError(500, "Internal server error during plan validation")

    summary = result.get("summary") or {"errors": 0, "warnings": 0}
    elapsed_ms = int((perf_counter() - t0) * 1000)

    logger.info(
        "validate_plan: finished po_code=%s ruleset_id=%s ok=%s passed=%s errors=%s warnings=%s elapsed_ms=%s",
        po_code,
        ruleset.id,
        bool(result.get("ok")),
        bool(result.get("passed")),
        summary.get("errors", 0),
        summary.get("warnings", 0),
        elapsed_ms,
    )

    return {
        "status": result.get("status"),
        "passed": bool(result.get("passed")),
        "ok": bool(result.get("ok")),
        "has_warnings": bool(result.get("has_warnings")),
        "metrics": result.get("metrics") or {},
        "constraints": result.get("constraints") or [],
        "violations": result.get("violations") or [],
        "summary": summary,
    }
    




# -----------------------------
# Endpoint
# -----------------------------
@router.post("/validate", response=ValidateResponse)
def validate_plan_endpoint(request, payload: ValidateRequest):
    plan_dict = payload.plan.dict()
    student_profile = getattr(request.user, "student_profile", None)
    enforce_total_cp = bool(payload.enforce_total_cp)

    return _validate_plan_core(
        request=request,
        po_code=payload.po_code,
        plan_dict=plan_dict,
        student_profile=student_profile,
        enforce_total_cp=enforce_total_cp,
    )




@router.post("/validate-me", response=ValidateResponse)
def validate_plan_me_endpoint(request, enforce_total_cp: bool = False):
    student_profile = getattr(request.user, "student_profile", None)
    if not student_profile:
        raise HttpError(400, "student_profile_missing")

    po_code = (student_profile.po_version.code or "").strip()
    if not po_code:
        if not student_profile.po_version_id:
            raise HttpError(400, "choose_program_first")
        po_code = student_profile.po_version.code

    raw_plan_dict = _build_student_plan_response(student_profile).to_dict()
    exam_attempts = raw_plan_dict.get("plan", {}).get("exam_attempts", [])
    
    # Deduplicate while preserving order
    def _dedupe(seq):
        seen = set()
        out = []
        for x in seq:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out

    plan_section = raw_plan_dict.get("plan", {}) or {}
    raw_items = plan_section.get("items", []) or []
    raw_buckets = plan_section.get("buckets", {}) or {}

    module_refs = []
    for item in raw_items:
        ref = item.get("ref") if isinstance(item, dict) else getattr(item, "ref", None)
        code = None
        if isinstance(ref, dict):
            code = ref.get("code")
        else:
            code = getattr(ref, "code", None)
        if code:
            module_refs.append(code)

    bucket_keys = list(raw_buckets.keys()) if isinstance(raw_buckets, dict) else []

    exam_periods = []
    for a in exam_attempts:
        ep = a.get("exam_period") if isinstance(a, dict) else getattr(a, "exam_period", None)
        if ep:
            exam_periods.append(ep)

    plan_dict = {
        "modules": _dedupe(module_refs),
        "buckets": _dedupe(bucket_keys),
        "exam_attempts": exam_attempts,
        "exam_periods": _dedupe(exam_periods),
    }


    return _validate_plan_core(
        request=request,
        po_code=po_code,
        plan_dict=plan_dict,
        student_profile=student_profile,
        enforce_total_cp=enforce_total_cp,
    )
