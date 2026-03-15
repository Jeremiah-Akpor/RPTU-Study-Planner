# apps/students/api/routes/plan.py

from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timezone as dt_timezone
import hashlib
import csv
import io
from pathlib import Path
from base64 import b64encode

from django.db import connection, transaction
from django.contrib.admin.models import LogEntry
from ninja import Router, Schema, File
from ninja.files import UploadedFile
from ninja.errors import HttpError
from django.http import HttpResponse
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.html import escape
from django.conf import settings
from ninja.security import django_auth

from apps.student.api.onboarding import _require_terms
from apps.catalog.models import (
    Bucket,
    Module,
    ModuleType,
    Program,
    Specialization,
    POSpecializationOption,
    PoBucket,
    PoBucketPurpose,
)
from apps.student.models import (
    OnboardingStatus,
    OnboardingProgress,
    CustomModule,
    ExamAttempt,
    PlannedModule,
    StudentProfile,
    StudentBucketModule,
    ModuleReplacement,
    StudentCalendarImport,
    _build_student_plan_response,
)
from apps.core.models import ExamPlanTemplate

from .schemas import (
    BucketData,
    CatalogModuleData,
    CustomModuleCreateIn,
    CustomModuleData,
    CustomModuleOut,
    CustomModuleUpdateIn,
    ExamAttemptItem,
    ExamAttemptCreateIn,
    ModuleReplacementApplyIn,
    ModuleReplacementOut,
    ModuleReplacementListOut,
    ModuleReplacementApplyOut,
    CalendarImportOut,
    CalendarImportListOut,
    ModuleRef,
    PlanItem,
    PlanItemCreateIn,
    PlanItemUpdateIn,
    ProfileUpdateIn,
    ProfileIdentityUpdateIn,
    StudentPlanPayload,
    StudentPlanProfileSnapshot,
    StudentPlanResponse,
)
from apps.core.methods import (
    get_module_by_code,
    get_custom_module_by_code,
    _get_active_po_version,
    _get_active_ruleset,
)
from apps.student.models.plan import regenerate_semester_plan, reset_plan_to_default
from apps.rules.services import validate_replacement_change
from apps.rules.models import ExamRule
from apps.rules.services.plan_engine import validate_plan

router = Router()


# -----------------------------
# Helpers
# -----------------------------


def _get_or_create_profile(user) -> StudentProfile:
    profile, _ = StudentProfile.objects.get_or_create(user=user)
    return profile



def _ref_to_lookup(
    student: StudentProfile, ref: ModuleRef
) -> Tuple[Optional[Module], Optional[CustomModule]]:
    """
    Resolve a ModuleRef into either a catalog Module or a student-owned CustomModule.
    """
    if ref.kind == "catalog":
        mod = get_module_by_code(ref.code)
        if mod is None:
            raise HttpError(404, f"Catalog module not found: {ref.code}")
        return mod, None
    # custom
    cm = get_custom_module_by_code(ref.code, student)
    if cm is None:
        raise HttpError(404, f"Custom module not found for student: {ref.code}")
    return None, cm


def _replacement_to_out(replacement: ModuleReplacement) -> ModuleReplacementOut:
    from_bucket_key = (
        replacement.from_bucket.bucket.key
        if replacement.from_bucket_id and replacement.from_bucket
        else None
    )
    to_bucket_key = (
        replacement.to_bucket.bucket.key
        if replacement.to_bucket_id and replacement.to_bucket
        else None
    )
    po_code = replacement.po_version.code if replacement.po_version_id else None
    return ModuleReplacementOut(
        id=replacement.id,
        created_at=replacement.created_at,
        updated_at=replacement.updated_at,
        from_module_code=replacement.from_module.code,
        to_module_code=replacement.to_module.code,
        from_module_name_en=replacement.from_module.name_en,
        from_module_name_de=replacement.from_module.name_de,
        to_module_name_en=replacement.to_module.name_en,
        to_module_name_de=replacement.to_module.name_de,
        from_bucket_key=from_bucket_key,
        to_bucket_key=to_bucket_key,
        rule_key=replacement.rule.key if replacement.rule_id else None,
        transfer_exam_state=bool(replacement.transfer_exam_state),
        irreversible=bool(replacement.irreversible),
        is_active=bool(replacement.is_active),
        notes=replacement.notes or "",
        po_code=po_code,
    )


def _unfold_ics_lines(content: str) -> List[str]:
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    lines = content.split("\n")
    unfolded: List[str] = []
    for line in lines:
        if not line:
            continue
        if line.startswith((" ", "\t")) and unfolded:
            unfolded[-1] += line[1:]
        else:
            unfolded.append(line)
    return unfolded


def _parse_ics_datetime(value: str) -> str:
    if not value:
        return ""
    try:
        if value.endswith("Z"):
            dt = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(
                tzinfo=dt_timezone.utc
            )
        elif "T" in value:
            fmt = "%Y%m%dT%H%M%S" if len(value) >= 15 else "%Y%m%dT%H%M"
            dt = datetime.strptime(value, fmt)
        else:
            dt = datetime.strptime(value, "%Y%m%d")
        return dt.isoformat()
    except ValueError:
        return value


def _parse_ics_events(content: str) -> List[Dict[str, str]]:
    events: List[Dict[str, str]] = []
    current: Optional[Dict[str, str]] = None
    for line in _unfold_ics_lines(content):
        if line == "BEGIN:VEVENT":
            current = {}
            continue
        if line == "END:VEVENT":
            if current is not None:
                events.append(current)
            current = None
            continue
        if current is None or ":" not in line:
            continue
        raw_key, value = line.split(":", 1)
        key = raw_key.split(";", 1)[0].upper()
        if key == "UID":
            current["uid"] = value.strip()
        elif key == "SUMMARY":
            current["summary"] = value.strip()
        elif key == "DTSTART":
            current["dtstart"] = _parse_ics_datetime(value.strip())
        elif key == "DTEND":
            current["dtend"] = _parse_ics_datetime(value.strip())
        elif key == "LOCATION":
            current["location"] = value.strip()
        elif key == "DESCRIPTION":
            current["description"] = value.strip()
    return events


def _calendar_import_to_out(entry: StudentCalendarImport) -> CalendarImportOut:
    return CalendarImportOut(
        id=entry.id,
        filename=entry.filename or "calendar.ics",
        created_at=entry.created_at,
        events=entry.events or [],
    )


def _exam_plan_template_path() -> Path:
    return Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / "exam_plan_template.csv"


def _exam_plan_html_template_path() -> Path:
    return Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / "exam_plan_template.html"


def _exam_plan_logo_path() -> Path:
    try:
        from constance import config
        if getattr(config, "EXAM_PLAN_LOGO", ""):
            return Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / str(config.EXAM_PLAN_LOGO)
    except Exception:
        pass
    return Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / "template_logo.png"


def _exam_plan_templates_from_db() -> tuple[str, str] | None:
    try:
        tpl = ExamPlanTemplate.objects.filter(key="default").first()
        if tpl and (tpl.csv_template.strip() or tpl.html_template.strip()):
            return tpl.csv_template, tpl.html_template
    except Exception:
        return None
    return None


def _collect_export_modules(profile: StudentProfile) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    spec_rows: List[Dict[str, str]] = []
    supp_rows: List[Dict[str, str]] = []

    spec_qs = (
        StudentBucketModule.objects.filter(
            student=profile, po_bucket__purpose=PoBucketPurpose.SPEC_SELECTION
        )
        .select_related("module")
        .order_by("semester", "module__code")
    )
    for row in spec_qs:
        module = row.module
        title = module.name_de or module.name_en or module.code
        spec_rows.append(
            {
                "code": module.code,
                "title": title,
                "ects": str(module.credit_points or ""),
                "semester": str(row.semester or ""),
            }
        )

    supp_qs = (
        StudentBucketModule.objects.filter(
            student=profile, po_bucket__purpose=PoBucketPurpose.SUPP_SELECTION
        )
        .select_related("module")
        .order_by("semester", "module__code")
    )
    for row in supp_qs:
        module = row.module
        title = module.name_de or module.name_en or module.code
        supp_rows.append(
            {
                "code": module.code,
                "title": title,
                "ects": str(module.credit_points or ""),
                "semester": str(row.semester or ""),
            }
        )

    custom_supp = (
        PlannedModule.objects.filter(
            student=profile, custom_module__bucket_hint=PoBucketPurpose.SUPP_SELECTION
        )
        .select_related("custom_module")
        .order_by("semester", "custom_module__code")
    )
    for row in custom_supp:
        cm = row.custom_module
        if not cm:
            continue
        supp_rows.append(
            {
                "code": cm.code or "",
                "title": cm.title or cm.code or "",
                "ects": str(cm.credit_points or ""),
                "semester": str(row.semester or ""),
            }
        )

    return spec_rows, supp_rows


def _fill_exam_plan_csv(profile: StudentProfile) -> str:
    db_templates = _exam_plan_templates_from_db()
    if db_templates and db_templates[0].strip():
        rows = list(csv.reader(db_templates[0].splitlines()))
    else:
        template_path = _exam_plan_template_path()
        if not template_path.exists():
            raise HttpError(404, "exam_plan_template_missing")
        with open(template_path, "r", encoding="utf-8") as f:
            rows = list(csv.reader(f))

    max_cols = max((len(r) for r in rows), default=0)
    rows = [r + [""] * (max_cols - len(r)) for r in rows]

    def find_row_index(label: str) -> Optional[int]:
        for idx, row in enumerate(rows):
            if row and row[0].strip().startswith(label):
                return idx
        return None

    full_name = profile.user.get_full_name().strip()
    if not full_name:
        full_name = profile.user.username or ""
    if "," not in full_name:
        parts = full_name.split()
        if len(parts) >= 2:
            full_name = f"{parts[-1]}, {' '.join(parts[:-1])}"

    idx_name = find_row_index("Name, Vorname:")
    if idx_name is not None:
        rows[idx_name][1] = full_name
    idx_mat = find_row_index("Matrikelnummer:")
    if idx_mat is not None:
        rows[idx_mat][1] = profile.matriculation_number or ""
    idx_mail = find_row_index("E-Mail-Adresse:")
    if idx_mail is not None:
        rows[idx_mail][1] = profile.user.email or ""

    now_label = timezone.now().strftime("%d.%m.%Y %H:%M")
    for row in rows:
        for col_idx, cell in enumerate(row):
            if "/" in cell and ":" in cell and cell.strip():
                row[col_idx] = now_label
                break
        else:
            continue
        break

    spec_rows, supp_rows = _collect_export_modules(profile)

    spec_header = find_row_index("Vertiefung")
    supp_header = find_row_index("Ergänzung")
    if spec_header is not None and supp_header is not None:
        spec_cols = spec_header + 1
        del rows[spec_cols + 1 : supp_header]
        insert_rows = []
        for entry in spec_rows:
            row = [""] * max_cols
            row[0] = entry["code"]
            row[2] = entry["title"]
            row[3] = entry["ects"]
            row[4] = entry["semester"]
            insert_rows.append(row)
        rows[spec_cols + 1 : spec_cols + 1] = insert_rows

        supp_header = find_row_index("Ergänzung")
        if supp_header is not None:
            supp_cols = supp_header + 1
            del rows[supp_cols + 1 :]
            insert_rows = []
            for entry in supp_rows:
                row = [""] * max_cols
                row[0] = entry["code"]
                row[2] = entry["title"]
                row[3] = entry["ects"]
                row[4] = entry["semester"]
                insert_rows.append(row)
            rows[supp_cols + 1 : supp_cols + 1] = insert_rows

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    return output.getvalue()


def _build_exam_plan_html(profile: StudentProfile) -> str:
    spec_rows, supp_rows = _collect_export_modules(profile)
    now_label = timezone.now().strftime("%d.%m.%Y %H:%M")
    full_name = profile.user.get_full_name().strip() or profile.user.username or ""
    email = profile.user.email or ""
    matric = profile.matriculation_number or ""
    logo_path = _exam_plan_logo_path()
    logo_data = ""
    if logo_path.exists():
        logo_data = b64encode(logo_path.read_bytes()).decode("utf-8")
    logo_src = f"data:image/png;base64,{logo_data}" if logo_data else ""
    logo_tag = f'<img class="logo" src="{logo_src}" />' if logo_src else ""

    db_templates = _exam_plan_templates_from_db()
    if db_templates and db_templates[1].strip():
        template = db_templates[1]
    else:
        template_path = _exam_plan_html_template_path()
        if not template_path.exists():
            raise HttpError(404, "exam_plan_html_template_missing")
        template = template_path.read_text(encoding="utf-8")

    def render_rows(rows: List[Dict[str, str]]) -> str:
        if not rows:
            return ""
        lines = []
        for entry in rows:
            lines.append(
                "<tr>"
                f"<td>{escape(entry['code'])}</td>"
                f"<td>{escape(entry['title'])}</td>"
                f"<td>{escape(entry['ects'])}</td>"
                f"<td>{escape(entry['semester'])}</td>"
                "<td></td>"
                "</tr>"
            )
        return "\n".join(lines)

    context = {
        "logo_tag": logo_tag,
        "now_label": escape(now_label),
        "full_name": escape(full_name),
        "matric": escape(matric),
        "email": escape(email),
        "spec_rows": render_rows(spec_rows),
        "supp_rows": render_rows(supp_rows),
    }
    return template.format_map(context).strip()


def _plan_dict_from_response(
    raw_plan_dict: Dict[str, Any],
    *,
    replace_from_code: Optional[str] = None,
    replace_to_code: Optional[str] = None,
    transfer_exam_state: bool = False,
) -> Dict[str, Any]:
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
    exam_attempts = plan_section.get("exam_attempts", []) or []

    if replace_from_code and replace_to_code:
        for item in raw_items:
            ref = item.get("ref") if isinstance(item, dict) else None
            if not isinstance(ref, dict):
                continue
            if ref.get("code") == replace_from_code:
                ref["code"] = replace_to_code

    if transfer_exam_state and replace_from_code and replace_to_code:
        for attempt in exam_attempts:
            ref = attempt.get("module_ref") if isinstance(attempt, dict) else None
            if not isinstance(ref, dict):
                continue
            if ref.get("code") == replace_from_code:
                ref["code"] = replace_to_code

    module_refs = []
    for item in raw_items:
        ref = item.get("ref") if isinstance(item, dict) else None
        code = ref.get("code") if isinstance(ref, dict) else None
        if code:
            module_refs.append(code)

    bucket_keys = list(raw_buckets.keys()) if isinstance(raw_buckets, dict) else []

    exam_periods = []
    for a in exam_attempts:
        ep = a.get("exam_period") if isinstance(a, dict) else None
        if ep:
            exam_periods.append(ep)

    return {
        "modules": _dedupe(module_refs),
        "buckets": _dedupe(bucket_keys),
        "exam_attempts": exam_attempts,
        "exam_periods": _dedupe(exam_periods),
    }





# -----------------------------
# Endpoints
# -----------------------------


@router.get("/me", response=StudentPlanResponse, auth=django_auth)
def get_my_plan(request):
    """
    Single-call UI payload:
    - plan items
    - deduplicated catalog/custom module metadata
    - bucket metadata (for selection UI)
    - exam attempts
    """
    profile = _get_or_create_profile(request.user)
    return _build_student_plan_response(profile)


@router.patch("/me/profile", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def update_profile(request, payload: ProfileUpdateIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    fields_set = getattr(payload, "__fields_set__", set())
    if not fields_set:
        raise HttpError(400, "no_profile_fields")

    old_target = profile.target_semesters
    old_avg = profile.avg_cp_per_semester

    if "avg_cp_per_semester" in fields_set:
        profile.avg_cp_per_semester = payload.avg_cp_per_semester
    if "target_semesters" in fields_set:
        profile.target_semesters = payload.target_semesters
    if "current_semester" in fields_set:
        profile.current_semester = payload.current_semester

    try:
        profile.full_clean()
        profile.save()
    except ValidationError as e:
        raise HttpError(400, str(e))

    changed_plan_fields = False
    if "avg_cp_per_semester" in fields_set:
        changed_plan_fields = changed_plan_fields or (old_avg != profile.avg_cp_per_semester)
    if "target_semesters" in fields_set:
        changed_plan_fields = changed_plan_fields or (old_target != profile.target_semesters)

    if payload.regenerate_plan or changed_plan_fields:
        regenerate_semester_plan(profile)

    return _build_student_plan_response(profile)


@router.patch("/me/profile/identity", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def update_profile_identity(request, payload: ProfileIdentityUpdateIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    auth_mode = get_auth_mode()
    if auth_mode == "oidc":
        blocked_fields = [
            field
            for field in ("first_name", "last_name", "email")
            if getattr(payload, field, None)
        ]
        if blocked_fields:
            raise HttpError(403, "identity_update_forbidden")

    user = profile.user
    if auth_mode != "oidc":
        if payload.first_name is not None:
            user.first_name = payload.first_name.strip()
        if payload.last_name is not None:
            user.last_name = payload.last_name.strip()
        if payload.email is not None:
            user.email = payload.email.strip()
        user.full_clean()
        user.save(update_fields=["first_name", "last_name", "email"])

    if payload.matriculation_number is not None:
        profile.matriculation_number = payload.matriculation_number.strip() or None
        profile.full_clean()
        profile.save(update_fields=["matriculation_number"])

    return _build_student_plan_response(profile)


class DeleteAccountOut(Schema):
    detail: str


@router.post("/me/delete-account", response=DeleteAccountOut, auth=django_auth)
@transaction.atomic
def delete_student_account(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    user = request.user
    if LogEntry._meta.db_table not in connection.introspection.table_names():
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(LogEntry)
    user.delete()
    return DeleteAccountOut(detail="account_deleted")


@router.post("/me/plan/reset-default", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def reset_plan_default(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    reset_plan_to_default(profile)
    regenerate_semester_plan(profile)
    return _build_student_plan_response(profile)


@router.get("/me/replacements", response=ModuleReplacementListOut, auth=django_auth)
def list_module_replacements(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    replacements = (
        ModuleReplacement.objects.filter(student=profile)
        .select_related(
            "from_module",
            "to_module",
            "from_bucket__bucket",
            "to_bucket__bucket",
            "rule",
            "po_version",
        )
        .order_by("-created_at")
    )
    return ModuleReplacementListOut(
        items=[_replacement_to_out(r) for r in replacements]
    )


@router.get("/me/calendar", response=CalendarImportListOut, auth=django_auth)
def list_calendar_imports(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    imports = (
        StudentCalendarImport.objects.filter(student=profile)
        .order_by("-created_at")
        .all()[:10]
    )
    return CalendarImportListOut(items=[_calendar_import_to_out(i) for i in imports])


@router.post("/me/calendar", response=CalendarImportOut, auth=django_auth)
def upload_calendar_import(request, file: UploadedFile = File(...)):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    raw = file.read() if file else b""
    if not raw:
        raise HttpError(400, "calendar_empty")
    content = raw.decode("utf-8", errors="ignore")
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    events = _parse_ics_events(content)
    entry = StudentCalendarImport.objects.create(
        student=profile,
        filename=getattr(file, "name", "") or "calendar.ics",
        content_hash=content_hash,
        content=content,
        events=events,
    )
    return _calendar_import_to_out(entry)


@router.delete("/me/calendar", response=CalendarImportListOut, auth=django_auth)
def clear_calendar_imports(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    StudentCalendarImport.objects.filter(student=profile).delete()
    return CalendarImportListOut(items=[])


@router.get("/me/exports/exam-plan.csv", auth=django_auth)
def export_exam_plan_csv(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    csv_content = _fill_exam_plan_csv(profile)
    response = HttpResponse(csv_content, content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="exam_plan_export.csv"'
    return response


@router.get("/me/exports/exam-plan.html", auth=django_auth)
def export_exam_plan_html(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    html = _build_exam_plan_html(profile)
    response = HttpResponse(html, content_type="text/html")
    response["Content-Disposition"] = 'inline; filename="exam_plan_export.html"'
    return response


@router.get("/me/exports/exam-plan.pdf", auth=django_auth)
def export_exam_plan_pdf(request):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)
    html = _build_exam_plan_html(profile)
    try:
        from weasyprint import HTML
    except Exception as exc:
        raise HttpError(500, f"pdf_renderer_unavailable: {exc}") from exc
    pdf_bytes = HTML(string=html).write_pdf()
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="exam_plan_export.pdf"'
    return response


@router.post("/me/replacements", response=ModuleReplacementApplyOut, auth=django_auth)
@transaction.atomic
def apply_module_replacement(request, payload: ModuleReplacementApplyIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.po_version_id:
        raise HttpError(400, "no_po_version")

    from_code = (payload.from_module_code or "").strip()
    to_code = (payload.to_module_code or "").strip()
    if not from_code or not to_code:
        raise HttpError(400, "missing_module_codes")

    result = validate_replacement_change(
        po_version=profile.po_version,
        from_module_code=from_code,
        to_module_code=to_code,
        specialization=profile.specialization,
    )
    if not result.get("ok"):
        raise HttpError(400, result)

    derived = result.get("derived") or {}
    from_module = get_module_by_code(from_code)
    to_module = get_module_by_code(to_code)
    if not from_module or not to_module:
        raise HttpError(404, "module_not_found")

    if ModuleReplacement.objects.filter(
        student=profile, from_module=from_module, irreversible=True
    ).exists():
        raise HttpError(400, "replacement_irreversible")
    if ModuleReplacement.objects.filter(
        student=profile,
        irreversible=True,
        is_active=True,
        from_module=to_module,
        to_module=from_module,
    ).exists():
        raise HttpError(400, "replacement_irreversible")

    planned_from = (
        PlannedModule.objects.filter(student=profile, module=from_module).first()
    )
    sbm_from = (
        StudentBucketModule.objects.filter(student=profile, module=from_module).first()
    )
    if not planned_from and not sbm_from:
        raise HttpError(400, "module_not_in_plan")

    ruleset = _get_active_ruleset(po_version=profile.po_version)
    if not ruleset:
        raise HttpError(400, "ruleset_not_found")

    temp_response = _build_student_plan_response(profile)
    plan_dict = _plan_dict_from_response(
        temp_response.to_dict(),
        replace_from_code=from_code,
        replace_to_code=to_code,
        transfer_exam_state=bool(derived.get("transfer_exam_state", True)),
    )
    validation = validate_plan(
        plan_dict,
        ruleset,
        student_profile=profile,
        enforce_total_cp=False,
    )
    if not validation.get("ok"):
        return ModuleReplacementApplyOut(
            ok=False,
            message="replacement_validation_failed",
            validation=validation,
        )

    existing_active = ModuleReplacement.objects.filter(
        student=profile, from_module=from_module, is_active=True
    ).first()
    if existing_active:
        existing_active.is_active = False
        existing_active.save(update_fields=["is_active", "updated_at"])

    from_bucket_key = derived.get("from_bucket_key")
    to_bucket_key = derived.get("to_bucket_key")
    from_bucket = (
        PoBucket.objects.filter(
            po_version=profile.po_version, bucket__key=from_bucket_key
        )
        .select_related("bucket")
        .first()
        if from_bucket_key
        else None
    )
    to_bucket = (
        PoBucket.objects.filter(
            po_version=profile.po_version, bucket__key=to_bucket_key
        )
        .select_related("bucket")
        .first()
        if to_bucket_key
        else None
    )

    rule = None
    if derived.get("ruleset_id") and derived.get("rule_key"):
        rule = (
            ExamRule.objects.filter(
                ruleset_id=derived.get("ruleset_id"), key=derived.get("rule_key")
            )
            .only("id", "key")
            .first()
        )

    replacement = ModuleReplacement.objects.create(
        student=profile,
        po_version=profile.po_version,
        rule=rule,
        from_module=from_module,
        to_module=to_module,
        from_bucket=from_bucket,
        to_bucket=to_bucket,
        transfer_exam_state=bool(derived.get("transfer_exam_state", True)),
        irreversible=bool(derived.get("irreversible", False)),
        is_active=True,
        notes=payload.notes or "",
    )

    # Apply replacement to plan items and bucket overrides
    planned_to = (
        PlannedModule.objects.filter(student=profile, module=to_module).first()
    )
    if planned_from:
        if planned_to:
            planned_from.delete()
        else:
            planned_from.module = to_module
            planned_from.save(update_fields=["module", "updated_at"])

    sbm_to = (
        StudentBucketModule.objects.filter(student=profile, module=to_module).first()
    )
    if sbm_to and to_bucket and sbm_to.po_bucket_id != to_bucket.id:
        sbm_to.po_bucket = to_bucket
        sbm_to.save(update_fields=["po_bucket", "updated_at"])
    if sbm_from and sbm_to and sbm_from.id != sbm_to.id:
        sbm_from.delete()
    elif sbm_from:
        sbm_from.module = to_module
        if to_bucket:
            sbm_from.po_bucket = to_bucket
        sbm_from.save(update_fields=["module", "po_bucket", "updated_at"])
        sbm_to = sbm_from
    elif not sbm_to and to_bucket:
        semester = 1
        if planned_from:
            semester = planned_from.semester
        elif planned_to:
            semester = planned_to.semester
        StudentBucketModule.objects.create(
            student=profile,
            po_bucket=to_bucket,
            module=to_module,
            semester=semester,
        )

    if replacement.transfer_exam_state:
        ExamAttempt.objects.filter(
            student=profile, module=from_module
        ).update(module=to_module, updated_at=timezone.now())

    return ModuleReplacementApplyOut(
        ok=True,
        replacement=_replacement_to_out(replacement),
    )


@router.post("/me/replacements/{replacement_id}/deactivate", response=ModuleReplacementOut, auth=django_auth)
@transaction.atomic
def deactivate_module_replacement(request, replacement_id: int):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    replacement = (
        ModuleReplacement.objects.filter(id=replacement_id, student=profile)
        .select_related(
            "from_module",
            "to_module",
            "from_bucket__bucket",
            "to_bucket__bucket",
            "rule",
            "po_version",
        )
        .first()
    )
    if not replacement:
        raise HttpError(404, "replacement_not_found")

    if replacement.irreversible:
        raise HttpError(400, "replacement_irreversible")

    if replacement.is_active:
        replacement.is_active = False
        replacement.save(update_fields=["is_active", "updated_at"])

    return _replacement_to_out(replacement)



@router.post("/plan/items", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def add_plan_item(request, payload: PlanItemCreateIn):
    profile = _get_or_create_profile(request.user)

    mod, cm = _ref_to_lookup(profile, payload.ref)
    if mod is not None:
        has_planned = PlannedModule.objects.filter(
            student=profile, module=mod
        ).exists()
        has_bucket = StudentBucketModule.objects.filter(
            student=profile, module=mod
        ).exists()
        if not (has_planned or has_bucket):
            raise HttpError(400, "module_not_in_plan")
    else:
        has_planned_custom = PlannedModule.objects.filter(
            student=profile, custom_module=cm
        ).exists()
        if not has_planned_custom:
            raise HttpError(400, "custom_module_not_in_plan")

    # Upsert semantics (since code is your "identifier"):
    # if already exists, update semester/status/note
    if mod is not None:
        obj, _ = PlannedModule.objects.update_or_create(
            student=profile,
            module=mod,
            defaults={
                "custom_module": None,
                "semester": payload.semester,
                "status": payload.status,
                "notes": payload.note or "",
            },
        )
    else:
        obj, _ = PlannedModule.objects.update_or_create(
            student=profile,
            custom_module=cm,
            defaults={
                "module": None,
                "semester": payload.semester,
                "status": payload.status,
                "notes": payload.note or "",
            },
        )

    return _build_student_plan_response(profile)


@router.patch(
    "/plan/items/{kind}/{code}", response=StudentPlanResponse, auth=django_auth
)
@transaction.atomic
def update_plan_item(request, kind: str, code: str, payload: PlanItemUpdateIn):
    profile = _get_or_create_profile(request.user)

    if kind not in ("catalog", "custom"):
        raise HttpError(400, "kind must be 'catalog' or 'custom'")

    if kind == "catalog":
        try:
            mod = Module.objects.get(code=code)
        except Module.DoesNotExist:
            raise HttpError(404, f"Catalog module not found: {code}")

        try:
            pm = PlannedModule.objects.get(student=profile, module=mod)
        except PlannedModule.DoesNotExist:
            raise HttpError(404, f"Plan item not found for module: {code}")

    else:
        try:
            cm = CustomModule.objects.get(student=profile, code=code)
        except CustomModule.DoesNotExist:
            raise HttpError(404, f"Custom module not found: {code}")

        try:
            pm = PlannedModule.objects.get(student=profile, custom_module=cm)
        except PlannedModule.DoesNotExist:
            raise HttpError(404, f"Plan item not found for custom module: {code}")

    if payload.semester is not None:
        semester = payload.semester
        if kind == "custom" and profile.target_semesters:
            semester = min(semester, profile.target_semesters)
        pm.semester = semester
    if payload.status is not None:
        pm.status = payload.status
    if payload.note is not None:
        pm.notes = payload.note

    pm.full_clean()
    pm.save()

    return _build_student_plan_response(profile)


@router.delete(
    "/plan/items/{kind}/{code}", response=StudentPlanResponse, auth=django_auth
)
@transaction.atomic
def delete_plan_item(request, kind: str, code: str):
    profile = _get_or_create_profile(request.user)

    if kind not in ("catalog", "custom"):
        raise HttpError(400, "kind must be 'catalog' or 'custom'")

    if kind == "catalog":
        try:
            mod = Module.objects.get(code=code)
        except Module.DoesNotExist:
            raise HttpError(404, f"Catalog module not found: {code}")
        PlannedModule.objects.filter(student=profile, module=mod).delete()
    else:
        PlannedModule.objects.filter(
            student=profile, custom_module__student=profile, custom_module__code=code
        ).delete()

    return _build_student_plan_response(profile)


@router.post(
    "/me/earned-credit-points/recalc", response=StudentPlanResponse, auth=django_auth
)
def recalc_earned_credit_points(request):
    profile = _get_or_create_profile(request.user)
    earned = profile.compute_earned_credit_points()
    profile.earned_credit_points = earned
    profile.save(update_fields=["earned_credit_points"])
    return _build_student_plan_response(profile)


@router.post("/me/exam-attempts", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def create_exam_attempt(request, payload: ExamAttemptCreateIn):
    profile = _get_or_create_profile(request.user)

    mod, cm = _ref_to_lookup(profile, payload.ref)
    kind = payload.kind or ExamAttempt.Kind.WRITTEN
    if kind not in {c[0] for c in ExamAttempt.Kind.choices}:
        raise HttpError(400, "invalid_exam_kind")

    status = (payload.status or "").strip()
    if status not in {c[0] for c in ExamAttempt.Status.choices}:
        raise HttpError(400, "invalid_exam_status")

    ExamAttempt.objects.create(
        student=profile,
        module=mod,
        custom_module=cm,
        exam_period=payload.exam_period,
        attempt_no=payload.attempt_no,
        kind=kind,
        status=status,
    )

    earned = profile.compute_earned_credit_points()
    profile.earned_credit_points = earned
    profile.save(update_fields=["earned_credit_points"])

    return _build_student_plan_response(profile)


@router.post(
    "/me/exam-attempts/{kind}/{code}/reset",
    response=StudentPlanResponse,
    auth=django_auth,
)
@transaction.atomic
def reset_exam_attempts(request, kind: str, code: str):
    profile = _get_or_create_profile(request.user)

    if kind not in ("catalog", "custom"):
        raise HttpError(400, "kind must be 'catalog' or 'custom'")

    if kind == "catalog":
        try:
            mod = Module.objects.get(code=code)
        except Module.DoesNotExist:
            raise HttpError(404, f"Catalog module not found: {code}")

        ExamAttempt.objects.filter(student=profile, module=mod).delete()
        PlannedModule.objects.filter(student=profile, module=mod).update(status="planned")
    else:
        try:
            cm = CustomModule.objects.get(student=profile, code=code)
        except CustomModule.DoesNotExist:
            raise HttpError(404, f"Custom module not found: {code}")

        ExamAttempt.objects.filter(student=profile, custom_module=cm).delete()
        PlannedModule.objects.filter(student=profile, custom_module=cm).update(status="planned")

    earned = profile.compute_earned_credit_points()
    profile.earned_credit_points = earned
    profile.save(update_fields=["earned_credit_points"])

    return _build_student_plan_response(profile)


# -----------------------------
# Custom module CRUD (student-owned)
# -----------------------------


@router.get("/custom-modules", response=List[CustomModuleOut], auth=django_auth)
def list_custom_modules(request):
    profile = _get_or_create_profile(request.user)
    qs = CustomModule.objects.filter(student=profile).order_by("code")
    return [
        CustomModuleOut(
            id="",  # not exposing DB ids; keep if you want, or remove from schema
            code=cm.code,
            title=cm.title,
            credit_points=cm.credit_points,
            bucket_hint=cm.bucket_hint or "",
            module_type=cm.module_type or None,
            offered_in=cm.offered_in,
        )
        for cm in qs
    ]


@router.post("/custom-modules", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def create_custom_module(request, payload: CustomModuleCreateIn):
    profile = _get_or_create_profile(request.user)

    module_type = payload.module_type or ModuleType.SONSTIGES
    if module_type not in {c[0] for c in ModuleType.choices}:
        raise HttpError(400, "invalid_module_type")

    offered_in = payload.offered_in or "WS/SS"
    if offered_in not in {"WS", "SS", "WS/SS"}:
        raise HttpError(400, "invalid_offered_in")

    # Upsert by (student, code)
    CustomModule.objects.update_or_create(
        student=profile,
        code=payload.code,
        defaults={
            "title": payload.title,
            "credit_points": payload.credit_points,
            "bucket_hint": payload.bucket_hint or "",
            "module_type": module_type,
            "offered_in": offered_in,
        },
    )

    return _build_student_plan_response(profile)


@router.patch("/custom-modules/{code}", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def update_custom_module(request, code: str, payload: CustomModuleUpdateIn):
    profile = _get_or_create_profile(request.user)

    try:
        cm = CustomModule.objects.get(student=profile, code=code)
    except CustomModule.DoesNotExist:
        raise HttpError(404, f"Custom module not found: {code}")

    if payload.title is not None:
        cm.title = payload.title
    if payload.credit_points is not None:
        cm.credit_points = payload.credit_points
    if payload.module_type is not None:
        cm.module_type = payload.module_type
    if payload.offered_in is not None:
        if payload.offered_in not in {"WS", "SS", "WS/SS"}:
            raise HttpError(400, "invalid_offered_in")
        cm.offered_in = payload.offered_in
    
    allowed = {"", "SUPP_SELECTION", "SPEC_SELECTION"}
    if payload.bucket_hint not in allowed:
        raise HttpError(400, "invalid_bucket_hint")
    
    if payload.bucket_hint is not None :
        cm.bucket_hint = payload.bucket_hint

    cm.full_clean()
    cm.save()

    return _build_student_plan_response(profile)


@router.delete("/custom-modules/{code}", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def delete_custom_module(request, code: str):
    profile = _get_or_create_profile(request.user)

    # Safe delete strategy:
    # - delete plan placements first (or rely on PROTECT and return error)
    PlannedModule.objects.filter(student=profile, custom_module__code=code).delete()
    ExamAttempt.objects.filter(student=profile, custom_module__code=code).delete()
    CustomModule.objects.filter(student=profile, code=code).delete()

    return _build_student_plan_response(profile)

@router.post("/me/supplementary-custom-modules", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def create_supplementary_custom_module(request, payload: CustomModuleCreateIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.program_id or not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    module_type = payload.module_type or ModuleType.SONSTIGES
    if module_type not in {c[0] for c in ModuleType.choices}:
        raise HttpError(400, "invalid_module_type")

    offered_in = payload.offered_in or "WS/SS"
    if offered_in not in {"WS", "SS", "WS/SS"}:
        raise HttpError(400, "invalid_offered_in")

    # Force hint regardless of what client sends
    CustomModule.objects.update_or_create(
        student=profile,
        code=payload.code,
        defaults={
            "title": payload.title,
            "credit_points": payload.credit_points,
            "bucket_hint": "SUPP_SELECTION",
            "module_type": module_type,
            "offered_in": offered_in,
        },
    )

    return _build_student_plan_response(profile)

@router.patch("/me/supplementary-custom-modules/{code}", response=StudentPlanResponse, auth=django_auth)
@transaction.atomic
def update_supplementary_custom_module(request, code: str, payload: CustomModuleUpdateIn):
    profile = _get_or_create_profile(request.user)
    _require_terms(profile)

    if not profile.program_id or not profile.po_version_id:
        raise HttpError(400, "choose_program_first")

    try:
        cm = CustomModule.objects.get(student=profile, code=code)
    except CustomModule.DoesNotExist:
        raise HttpError(404, f"Custom module not found: {code}")

    # Optional: prevent editing a non-supplementary custom module via this endpoint
    if (cm.bucket_hint or "").strip() != "SUPP_SELECTION":
        raise HttpError(400, "custom_module_not_supplementary")

    if payload.title is not None:
        cm.title = payload.title
    if payload.credit_points is not None:
        cm.credit_points = payload.credit_points
    if payload.module_type is not None:
        cm.module_type = payload.module_type
    if payload.offered_in is not None:
        if payload.offered_in not in {"WS", "SS", "WS/SS"}:
            raise HttpError(400, "invalid_offered_in")
        cm.offered_in = payload.offered_in

    # Force hint (ignore payload.bucket_hint)
    cm.bucket_hint = "SUPP_SELECTION"

    cm.full_clean()
    cm.save()

    return _build_student_plan_response(profile)
from apps.core.utils.auth_settings import get_auth_mode
