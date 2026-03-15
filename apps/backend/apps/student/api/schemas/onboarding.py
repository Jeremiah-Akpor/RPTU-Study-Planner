
from ninja import Schema
from typing import Optional, List
from apps.student.models import StudentProfile
from apps.rules.api.schemas import ValidateResponse

# ---------------------------
# Schemas
# ---------------------------


class ProfileSnapshotOut(Schema):
    program_code: str = ""
    po_code: str = ""
    specialization_key: str = ""  # Specialization uses 'key' in your model. :contentReference[oaicite:3]{index=3}
    starting_semester: str = ""
    current_semester: int = 1
    target_semesters: int | None = None
    avg_cp_per_semester: int | None = None
    earned_credit_points: int | None = None
    onboarding_status: str
    onboarding_progress: str
    matriculation_number: str = ""
    terms_accepted_at: str | None = None
    terms_version: str = ""


class ProgramPickIn(Schema):
    program_code: str
    starting_semester: str  # e.g. "2025W"


class SpecializationPickIn(Schema):
    specialization_key: str


class SpecializationModulesPickIn(Schema):
    module_codes: List[str]

class SupplementaryModulesPickIn(Schema):
    module_codes: List[str]

class SupplementaryCustomPickIn(Schema):
    custom_codes: list[str]
    semester: int = 1  # or require it
    
class TermsOut(Schema):
    terms_version: str
    terms_content: str


class SpecializationModulesOut(Schema):
    profile: ProfileSnapshotOut
    validation: ValidateResponse

class ProgramPickIn(Schema):
    program_code: str
    starting_semester: str
    matriculation_number: Optional[str] = None
    target_semesters: Optional[int] = None


def _to_snapshot(profile: StudentProfile) -> ProfileSnapshotOut:
    return ProfileSnapshotOut(
        program_code=profile.program.code if profile.program_id else "",
        po_code=profile.po_version.code if profile.po_version_id else "",
        specialization_key=profile.specialization.key if profile.specialization_id else "",
        starting_semester=profile.starting_semester or "",
        current_semester=profile.current_semester or 1,
        target_semesters=profile.target_semesters,
        avg_cp_per_semester=profile.avg_cp_per_semester,
        earned_credit_points=profile.earned_credit_points,
        onboarding_status=profile.onboarding_status,
        onboarding_progress=profile.onboarding_progress,
        matriculation_number=profile.matriculation_number or "",
        terms_accepted_at=profile.terms_accepted_at.isoformat() if profile.terms_accepted_at else None,
        terms_version=profile.terms_version or "",
    )
