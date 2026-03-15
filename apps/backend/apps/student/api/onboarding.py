
import os
import json
import logging
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from ninja import Router
from ninja.errors import HttpError

from ninja.security import django_auth
from apps.student.models import (
    StudentProfile,
    OnboardingStatus,
    OnboardingProgress,
    StudentBucketModule,
    PlannedModule,
    CustomModule,
    
    
)

from apps.catalog.models import (
    Program,
    POVersion,
    Specialization,
    PoBucket,
    BucketType,
    ModuleBucket,
    SpecModule,
    Module,
    DenyList,
    PoBucketPurpose,
)
from apps.catalog.models.specialization import POSpecializationOption
from apps.rules.services.plan_engine import validate_plan
from apps.core.methods import _get_active_ruleset
from .schemas import (
    ProfileSnapshotOut,
    ProgramPickIn,
    SpecializationPickIn,
    SpecializationModulesPickIn,
    SupplementaryModulesPickIn,
    SupplementaryCustomPickIn,
    TermsOut,
    SpecializationModulesOut,
    _to_snapshot,
)
from apps.core.utils.data_picker import default_data_root
from apps.core.models import TermsAndConditions
from apps.student.models.plan import _build_student_plan_response, regenerate_semester_plan
from django.http import HttpRequest

DEFAULT_DATA_DIR = default_data_root()

router = Router()

# -----------------------------
# Logging setup
# -----------------------------
logger = logging.getLogger(__name__)


# ---------------------------
# Helpers
# ---------------------------


def _denylisted_codes_for_profile(profile: StudentProfile, codes: list[str]) -> set[str]:
    """
    Return the subset of `codes` that are denied for (program, optional po_version).
    DenyList supports program-wide (po_version NULL) and PO-specific rows. :contentReference[oaicite:3]{index=3}
    """
    if not codes or not profile.program_id:
        return set()

    po_id = profile.po_version_id
    qs = (
        DenyList.objects
        .filter(program_id=profile.program_id)
        .filter(po_version_id__in=[None, po_id])
        .filter(denied_module__code__in=codes)
        .values_list("denied_module__code", flat=True)
    )
    return set(qs)


def _get_or_create_profile(user) -> StudentProfile:
    profile, _ = StudentProfile.objects.get_or_create(user=user)
    return profile


def _terms_version_current() -> str:
    try:
        active = (
            TermsAndConditions.objects.filter(is_active=True)
            .order_by("-updated_at")
            .first()
        )
        if active:
            return active.version
    except Exception:
        pass

    return getattr(settings, "TERMS_VERSION", "2026-01-01")


def _terms_accepted(profile: StudentProfile) -> bool:
    return (
        profile.terms_accepted_at is not None
        and (profile.terms_version or "").strip() != ""
    )


def _require_terms(profile: StudentProfile) -> None:
    if not _terms_accepted(profile):
        raise HttpError(400, "terms_not_accepted")


def _extract_lang(request: HttpRequest) -> str:
    """
    Extract language from JSON body, form/query params, or request.LANGUAGE_CODE.
    Defaults to 'en'.
    """
    lang = None
    if request.body:
        try:
            parsed = json.loads(request.body.decode() or "{}")
            lang = parsed.get("lang")
        except Exception:
            logger.warning("get_terms: failed to parse JSON body for lang")

    lang = lang or request.POST.get("lang") or request.GET.get("lang") or getattr(request, "LANGUAGE_CODE", None)
    return (lang or "en").strip().lower()


def _get_active_po_for_program(program: Program) -> POVersion:
    po = (
        POVersion.objects.filter(program=program, status="active")
        .order_by("-effective_from")
        .first()
    )
    if not po:
        raise HttpError(400, "no_active_po_for_program")
    return po


def _po_requires_specialization(po: POVersion) -> bool:
    # Allowed specializations for a PO are explicitly mapped here.
    return POSpecializationOption.objects.filter(po_version=po).exists()


def _specialization_allowed_for_po(po: POVersion, spec: Specialization) -> bool:
    return POSpecializationOption.objects.filter(
        po_version=po, specialization=spec
    ).exists()


def _has_spec_module_selection(profile: StudentProfile) -> bool:
    if not profile.po_version_id:
        return False

    spec_pb = (
        PoBucket.objects
        .filter(po_version=profile.po_version, purpose="SPEC_SELECTION")
        .first()
    )
    if not spec_pb:
        return False

    return StudentBucketModule.objects.filter(student=profile, po_bucket=spec_pb).exists()


def _has_supp_module_selection(profile: StudentProfile) -> bool:
    if not profile.po_version_id:
        return False

    supp_pb = (
        PoBucket.objects
        .filter(po_version=profile.po_version, purpose="SUPP_SELECTION")
        .first()
    )
    if not supp_pb:
        return False

    return StudentBucketModule.objects.filter(student=profile, po_bucket=supp_pb).exists()


def _compute_next_progress(profile: StudentProfile) -> OnboardingProgress:
    # Step 1: Terms
    if not _terms_accepted(profile):
        return OnboardingProgress.ACCEPTED_TERMS

    # Step 2: Program + semester + PO
    if not profile.program_id or not (profile.starting_semester or "").strip() or not profile.po_version_id:
        return OnboardingProgress.CHOOSING_PROGRAM

    # Step 3: Specialization (conditional)
    if _po_requires_specialization(profile.po_version) and not profile.specialization_id:
        return OnboardingProgress.CHOOSING_SPECIALIZATION

    # Step 4: Specialization modules (conditional)
    # Only relevant if PO requires specialization (and you want module picking as part of onboarding)
    if _po_requires_specialization(profile.po_version):
        # If student has specialization but hasn't selected modules yet -> show this step
        if profile.specialization_id and not _has_spec_module_selection(profile):
            return OnboardingProgress.CHOOSING_SPECIALIZATION_MODULES

    # Step 5: Supplementary modules (if a supplementary selection bucket exists)
    if profile.po_version_id and not _has_supp_module_selection(profile):
        supp_exists = PoBucket.objects.filter(
            po_version=profile.po_version, purpose="SUPP_SELECTION"
        ).exists()
        if supp_exists:
            return OnboardingProgress.CHOOSING_SUPPLEMENTARY_MODULES

    return OnboardingProgress.DONE


def _sync_onboarding(profile: StudentProfile) -> StudentProfile:
    next_step = _compute_next_progress(profile)
    profile.onboarding_progress = next_step

    if next_step == OnboardingProgress.DONE:
        profile.onboarding_status = OnboardingStatus.COMPLETED
    else:
        profile.onboarding_status = OnboardingStatus.IN_PROGRESS

    # Validate + persist
    try:
        profile.full_clean()
        profile.save(update_fields=["onboarding_status", "onboarding_progress"])
    except ValidationError as e:
        raise HttpError(400, str(e))
    return profile


def _get_selection_po_bucket(profile: StudentProfile, purpose: str) -> PoBucket:
    pb = (
        PoBucket.objects
        .select_related("bucket")
        .filter(po_version=profile.po_version, purpose=purpose)
        .first()
    )
    if not pb:
        raise HttpError(400, f"{purpose.lower()}_bucket_missing")
    return pb


# ---------------------------
# Endpoints
# ---------------------------

@router.post("/me/get-terms", response=TermsOut, auth=django_auth)
def get_terms(request: HttpRequest):
    """
    Returns terms content. Reads language from JSON body {"lang": "..."},
    falling back to form/query params or request.LANGUAGE_CODE.
    """
    language_code = _extract_lang(request)
    terms_version = (_terms_version_current() or "").strip()

    terms_row = None
    try:
        terms_row = (
            TermsAndConditions.objects.filter(version=terms_version)
            .order_by("-updated_at")
            .first()
        )
    except Exception:
        terms_row = None

    candidate_paths = [
        (Path(DEFAULT_DATA_DIR) / "Terms_Conditions" / terms_version / f"{language_code}.md").resolve(),
        (Path(DEFAULT_DATA_DIR) / "terms_conditions" / terms_version / f"{language_code}.md").resolve(),
    ]
    terms_file_path = next((p for p in candidate_paths if p.exists()), None)

    logger.info(
        "get_terms: request",
        extra={
            "lang": language_code,
            "terms_version": terms_version,
            "candidates": [str(p) for p in candidate_paths],
            "found": str(terms_file_path) if terms_file_path else None,
            "user_id": getattr(request.user, "id", None),
        },
    )

    if terms_row:
        if language_code == "de":
            terms_content = terms_row.content_de or terms_row.content_en
        else:
            terms_content = terms_row.content_en or terms_row.content_de
    else:
        if not terms_file_path:
            raise HttpError(404, "terms_file_not_found")
        with open(terms_file_path, "r", encoding="utf-8") as f:
            terms_content = f.read()

    return TermsOut(
        terms_version=terms_version,
        terms_content=terms_content,
    )

@router.post("/me/accept-terms", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def accept_terms(request):
    profile = _get_or_create_profile(request.user)

    profile.terms_accepted_at = timezone.now()
    profile.terms_version = _terms_version_current()

    # Do not let client control onboarding; compute server-side
    profile.full_clean()
    profile.save(update_fields=["terms_accepted_at", "terms_version"])

    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)


@router.post("/me/program", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def set_program_and_semester(request, payload: ProgramPickIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    program = Program.objects.filter(code=payload.program_code).first()
    if not program:
        raise HttpError(400, "invalid_program_code")

    po = _get_active_po_for_program(program)
    if not po:
        raise HttpError(400, "no_active_po_for_program")

    profile.program = program
    profile.starting_semester = (payload.starting_semester or "").strip()
    profile.po_version = po

    # persist matriculation number
    mat = (payload.matriculation_number or "").strip()
    profile.matriculation_number = mat or None
    if payload.target_semesters:
        profile.target_semesters = payload.target_semesters

    # Program change invalidates specialization
    profile.specialization = None

    ## --- wipe any previous bucket-based selections (SPEC / SUPP) ---
    spec_pb = PoBucket.objects.filter(po_version=po, purpose=PoBucketPurpose.SPEC_SELECTION).first()
    if spec_pb:
        StudentBucketModule.objects.filter(student=profile, po_bucket=spec_pb).delete()

    supp_pb = PoBucket.objects.filter(po_version=po, purpose=PoBucketPurpose.SUPP_SELECTION).first()
    if supp_pb:
        StudentBucketModule.objects.filter(student=profile, po_bucket=supp_pb).delete()

    try:
        profile.full_clean()
        profile.save()
    except ValidationError as e:
        raise HttpError(400, str(e))

    # Auto-add mandatory (CORE/THESIS) curriculum modules to planned modules for this student.
    core_thesis_pbs = PoBucket.objects.filter(
        po_version=po,
        bucket_type__in=[BucketType.CORE, BucketType.THESIS],
        purpose=PoBucketPurpose.CURRICULUM,
    )
    bucket_ids = list(core_thesis_pbs.values_list("bucket_id", flat=True))
    if bucket_ids:
        # Determine starting season for correct semester mapping
        start = (profile.starting_semester or "").strip().upper()
        is_winter = start.endswith("W") or start.endswith("WS")

        mandatory_modules = (
            Module.objects.filter(bucket_placements__bucket_id__in=bucket_ids)
            .distinct()
        )
        for mod in mandatory_modules:
            # Prefer bucket-specific semester hints if present
            sem = mod.bucket_placements.filter(bucket_id__in=bucket_ids).values_list(
                "ws_semester" if is_winter else "ss_semester", flat=True
            ).first() or 1

            PlannedModule.objects.update_or_create(
                student=profile,
                module=mod,
                defaults={
                    "custom_module": None,
                    "semester": sem,
                    "status": PlannedModule.Status.PLANNED,
                    "notes": "",
                },
            )

    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)


@router.post("/me/reset-program", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def reset_program(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    profile.program = None
    profile.po_version = None
    profile.starting_semester = ""
    profile.specialization = None
    profile.matriculation_number = None

    # Clear any bucket selections tied to a prior program
    StudentBucketModule.objects.filter(student=profile).delete()
    PlannedModule.objects.filter(student=profile).delete()

    try:
        profile.full_clean()
        profile.save()
    except ValidationError as e:
        raise HttpError(400, str(e))

    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)



@router.post("/me/specialization", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def set_specialization(request, payload: SpecializationPickIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    spec = Specialization.objects.filter(key=payload.specialization_key).first()
    if not spec:
        raise HttpError(400, "invalid_specialization_key")

    if not _specialization_allowed_for_po(profile.po_version, spec):
        raise HttpError(400, "specialization_not_allowed_for_po")

    profile.specialization = spec

    try:
        profile.full_clean()
        profile.save()
    except ValidationError as e:
        raise HttpError(400, str(e))

    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)


@router.post("/me/clear-specialization", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def clear_specialization(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    profile.specialization = None

    # Clear specialization module selections
    spec_pb = PoBucket.objects.filter(
        po_version=profile.po_version,
        purpose="SPEC_SELECTION"
    ).first()
    if spec_pb:
        StudentBucketModule.objects.filter(student=profile, po_bucket=spec_pb).delete()

    try:
        profile.full_clean()
        profile.save()
    except ValidationError as e:
        raise HttpError(400, str(e))

    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)


@router.post(
    "/me/specialization-modules", response=SpecializationModulesOut, auth=django_auth
)
@transaction.atomic
def choose_specialization_modules(request, payload: SpecializationModulesPickIn):
    """
    Persist specialization-module selections as StudentBucketModule rows tied to the PO's
    SPEC_SELECTION PoBucket, so bucket-based metrics/constraints can see them.

    Validates:
      - terms accepted
      - program/po chosen
      - specialization chosen AND allowed for PO
      - requested modules belong to specialization (SpecModule)
    """
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    if not profile.specialization_id:
        raise HttpError(400, "choose_specialization_first")

    # Specialization must be allowed for the current PO
    if not POSpecializationOption.objects.filter(
        po_version=profile.po_version,
        specialization=profile.specialization,
    ).exists():
        raise HttpError(400, "specialization_not_allowed_for_po")

    # Spec selection bucket for this PO
    spec_pb = _get_selection_po_bucket(profile, PoBucketPurpose.SPEC_SELECTION)

    # Normalize requested codes (dedupe, keep stable order)
    seen = set()
    requested = []
    for c in payload.module_codes or []:
        c = (c or "").strip()
        if not c or c in seen:
            continue
        seen.add(c)
        requested.append(c)

    if not requested:
        # Decide your UX: either allow empty (means "none selected") or reject.
        # I recommend reject during onboarding:
        raise HttpError(400, "no_modules_selected")
    
    # Denylist check
    denied = _denylisted_codes_for_profile(profile, requested)
    if denied:
        raise HttpError(400, f"module_denied: {', '.join(sorted(denied))}")


    # Allowed modules for specialization
    # Optional: if SpecModule.allowed_in exists and you only want VERT/BOTH, filter it here.
    allowed_qs = (
        SpecModule.objects.filter(specialization=profile.specialization)
        .select_related("module")
        .values_list("module__code", flat=True)
    )
    allowed_codes = set(allowed_qs)

    unknown = [c for c in requested if c not in allowed_codes]
    if unknown:
        raise HttpError(
            400, f"invalid_specialization_module_codes: {', '.join(unknown)}"
        )

    # Fetch module objects for insert
    modules = list(Module.objects.filter(code__in=requested))
    code_to_module = {m.code: m for m in modules}

    # Safety: should never happen if unknown check passed
    missing_objs = [c for c in requested if c not in code_to_module]
    if missing_objs:
        raise HttpError(400, f"modules_not_found: {', '.join(missing_objs)}")

    # Replace existing selections for this student + this selection bucket
    StudentBucketModule.objects.filter(student=profile, po_bucket=spec_pb).delete()

    StudentBucketModule.objects.bulk_create(
        [
            StudentBucketModule(
                student=profile,
                po_bucket=spec_pb,
                module=code_to_module[c],
                status="planned",
                semester=1,
                notes="",
            )
            for c in requested
        ],
        ignore_conflicts=True,
    )

    # Validate plan server-side; only advance onboarding if validation passes.
    po_code = profile.po_version.code
    ruleset = _get_active_ruleset(po_code=po_code)
    if not ruleset:
        raise HttpError(404, f"Active ruleset for PO Version {po_code} not found")

    raw_plan = _build_student_plan_response(profile).to_dict()
    exam_attempts = raw_plan.get("plan", {}).get("exam_attempts", [])
    plan_dict = {
        "modules": [
            item.get("ref", {}).get("code")
            for item in raw_plan.get("plan", {}).get("items", [])
            if item.get("ref", {}).get("code")
        ],
        "buckets": list((raw_plan.get("plan", {}).get("buckets", {}) or {}).keys()),
        "exam_attempts": exam_attempts,
        "exam_periods": [
            a.get("exam_period") for a in exam_attempts if a.get("exam_period")
        ],
    }

    result = validate_plan(plan_dict, ruleset, student_profile=profile)
    if result.get("passed") or not (result.get("violations") or []):
        profile = _sync_onboarding(profile)

    return SpecializationModulesOut(
        profile=_to_snapshot(profile),
        validation=result,
    )


@router.post("/me/supplementary-modules", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def choose_supplementary_modules(request, payload: SupplementaryModulesPickIn):
    """
    Persist supplementary-module selections into the PO's SUPP_SELECTION bucket.

    Allowed supplementary modules (based on PO slide):
      1) Any modules that are in ERG buckets for this PO version
      2) Informatics modules from other specializations (i.e. SpecModule of other specs allowed in this PO),
         excluding the student's chosen specialization

    Also: selected modules must NOT be part of the denylist. 
    """
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.program_id or not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    # If you require specialization before allowing cross-specialization electives:
    if not profile.specialization_id:
        raise HttpError(400, "choose_specialization_first")

    # Supplemental selection bucket for this PO
    supp_pb = _get_selection_po_bucket(profile, "SUPP_SELECTION")

    # Normalize requested (dedupe, preserve order)
    seen = set()
    requested: list[str] = []
    for c in (payload.module_codes or []):
        c = (c or "").strip()
        if not c or c in seen:
            continue
        seen.add(c)
        requested.append(c)

    if not requested:
        raise HttpError(400, "no_modules_selected")

    # -------------------------
    # Build allowed set
    # -------------------------

    # (A) Modules from ERG curriculum buckets in this PO
    erg_bucket_keys = set(
        PoBucket.objects.filter(
            po_version=profile.po_version,
            bucket_type=BucketType.ERG,
        ).select_related("bucket").values_list("bucket__key", flat=True)
    )

    allowed_from_erg = set(
        ModuleBucket.objects.filter(
            bucket__key__in=erg_bucket_keys
        ).values_list("module__code", flat=True)
    )

    # (B) Modules from OTHER specializations (only among specializations allowed in this PO)
    # Ensure student's specialization is allowed for the PO
    if not POSpecializationOption.objects.filter(
        po_version=profile.po_version,
        specialization=profile.specialization,
    ).exists():
        raise HttpError(400, "specialization_not_allowed_for_po")

    # All specializations allowed in this PO, excluding chosen one
    other_specs = POSpecializationOption.objects.filter(
        po_version=profile.po_version,
    ).exclude(
        specialization=profile.specialization
    ).values_list("specialization_id", flat=True)

    # SpecModule rows for those other specs
    allowed_from_other_specs = set(
        SpecModule.objects.filter(
            specialization_id__in=list(other_specs)
        ).values_list("module__code", flat=True)
    )

    allowed_codes = allowed_from_erg | allowed_from_other_specs

    # Validate membership
    unknown = [c for c in requested if c not in allowed_codes]
    if unknown:
        raise HttpError(400, f"invalid_supplementary_module_codes: {', '.join(unknown)}")

    # Denylist check (program-wide + optional PO-specific) 
    denied = _denylisted_codes_for_profile(profile, requested)
    if denied:
        raise HttpError(400, f"module_denied: {', '.join(sorted(denied))}")

    # Fetch module objects for insert
    modules = list(Module.objects.filter(code__in=requested))
    code_to_module = {m.code: m for m in modules}

    missing_objs = [c for c in requested if c not in code_to_module]
    if missing_objs:
        raise HttpError(400, f"modules_not_found: {', '.join(missing_objs)}")

    # Replace existing supplementary selection for this student
    StudentBucketModule.objects.filter(student=profile, po_bucket=supp_pb).delete()
    StudentBucketModule.objects.bulk_create(
        [
            StudentBucketModule(student=profile, po_bucket=supp_pb, module=code_to_module[c])
            for c in requested
        ],
        ignore_conflicts=True,
    )

    # Enforce total credit points rule if defined
    po_code = profile.po_version.code
    ruleset = _get_active_ruleset(po_code=po_code)
    if ruleset and ruleset.required_total_credit_points:
        raw_plan = _build_student_plan_response(profile).to_dict()
        exam_attempts = raw_plan.get("plan", {}).get("exam_attempts", [])
        plan_dict = {
            "modules": [
                item.get("ref", {}).get("code")
                for item in raw_plan.get("plan", {}).get("items", [])
                if item.get("ref", {}).get("code")
            ],
            "buckets": list((raw_plan.get("plan", {}).get("buckets", {}) or {}).keys()),
            "exam_attempts": exam_attempts,
            "exam_periods": [
                a.get("exam_period") for a in exam_attempts if a.get("exam_period")
            ],
        }
        result = validate_plan(
            plan_dict,
            ruleset,
            student_profile=profile,
            enforce_total_cp=True,
        )
        if not result.get("passed"):
            violations = result.get("violations") or []
            violation = violations[0] if violations else None
            message = (
                (violation or {}).get("message_en")
                or "Supplementary selection failed."
            )
            raise HttpError(400, message)

    regenerate_semester_plan(profile)
    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)


@router.post("/me/clear-supplementary", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def clear_supplementary_modules(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.program_id or not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    supp_pb = _get_selection_po_bucket(profile, "SUPP_SELECTION")
    StudentBucketModule.objects.filter(student=profile, po_bucket=supp_pb).delete()

    profile.onboarding_status = OnboardingStatus.IN_PROGRESS
    profile.onboarding_progress = OnboardingProgress.CHOOSING_SPECIALIZATION_MODULES
    profile.save(update_fields=["onboarding_status", "onboarding_progress"])

    return _to_snapshot(profile)



@router.post("/me/supplementary-custom/pick", response=ProfileSnapshotOut, auth=django_auth)
@transaction.atomic
def pick_supplementary_custom_modules(request, payload: SupplementaryCustomPickIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.program_id or not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    # Normalize codes
    seen = set()
    codes = []
    for c in (payload.custom_codes or []):
        c = (c or "").strip()
        if not c or c in seen:
            continue
        seen.add(c)
        codes.append(c)

    if not codes:
        raise HttpError(400, "no_custom_modules_selected")

    # Load custom modules and ensure they belong to student
    cms = list(CustomModule.objects.filter(student=profile, code__in=codes))
    found = {cm.code: cm for cm in cms}
    missing = [c for c in codes if c not in found]
    if missing:
        raise HttpError(404, f"custom_module_not_found: {', '.join(missing)}")

    # Enforce that these customs are tagged as supplementary
    wrong_hint = [cm.code for cm in cms if (cm.bucket_hint or "").strip() != PoBucketPurpose.SUPP_SELECTION]
    if wrong_hint:
        raise HttpError(400, f"custom_module_not_supplementary: {', '.join(wrong_hint)}")

    # OPTIONAL denylist collision check:
    # If a custom code matches a denied catalog module code, block it (nice safety feature).
    denied = set(
        DenyList.objects.filter(program_id=profile.program_id)
        .filter(po_version_id__in=[None, profile.po_version_id])
        .filter(denied_module__code__in=codes)
        .values_list("denied_module__code", flat=True)
    )
    if denied:
        raise HttpError(400, f"module_denied: {', '.join(sorted(denied))}")

    # Create/Upsert PlannedModule items referencing those custom modules
    target_semesters = profile.target_semesters or None
    capped_semester = payload.semester
    if target_semesters and capped_semester > target_semesters:
        capped_semester = target_semesters
    for cm in cms:
        PlannedModule.objects.update_or_create(
            student=profile,
            custom_module=cm,
            defaults={
                "module": None,
                "semester": capped_semester,
                "status": "planned",
                "notes": cm.notes or "",
            },
        )

    profile = _sync_onboarding(profile)
    return _to_snapshot(profile)
