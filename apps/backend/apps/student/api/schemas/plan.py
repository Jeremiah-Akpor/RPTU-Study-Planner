from typing import Any, Dict, List, Literal, Optional, Union
from datetime import datetime

from ninja import Schema
from pydantic import Field, model_validator
from dataclasses import dataclass


# -----------------------------
# Shared / small building blocks
# -----------------------------

ModuleRefKind = Literal["catalog", "custom"]


class ModuleRef(Schema):
    kind: ModuleRefKind
    code: str = Field(..., min_length=1, max_length=64)


class StudentPlanItemStatus(str):
    # keep as str for easy interop; you can replace with Literal later
    pass


class PlanItem(Schema):
    """
    One placement in the student's plan (semester + status + note).
    No duplicated module details here.
    """
    ref: ModuleRef
    semester: int = Field(..., ge=1)
    status: Literal["planned", "passed", "failed"] = "planned"
    note: str = ""
    


class CatalogModuleData(Schema):
    """
    Expanded catalog metadata for UI rendering.
    Keyed by module code in the response.
    """
    code: str
    name_de: Optional[str] = None
    name_en: Optional[str] = None
    credit_points: int = Field(..., ge=0)
    area: Optional[str] = None  # e.g. CORE/VERT/ERG/THESIS
    offered_in: Optional[str] = None
    url: Optional[str] = None
    bucket: Optional[str] = None
    parent_bucket: Optional[str] = None
    attempts: Optional[int] = None
    max_attempts: Optional[int] = None


class CustomModuleData(Schema):
    """
    Expanded custom module metadata (student-owned).
    Keyed by custom module code in the response.
    """
    code: str
    title: str
    credit_points: int = Field(..., ge=0)
    bucket_hint: str = ""
    module_type: Optional[str] = None
    offered_in: Optional[str] = None
    attempts: Optional[int] = None
    max_attempts: Optional[int] = None


class BucketData(Schema):
    """
    Optional: expanded bucket metadata for UI.
    Keyed by bucket key in the response.
    """
    key: str
    name_de: Optional[str] = None
    name_en: Optional[str] = None
    bucket_type: Optional[str] = None  # your Bucket.bucket_type enum value


class ExamAttemptItem(Schema):
    """
    UI schema for attempts (guide-only; no grade).
    """
    module_ref: ModuleRef
    kind: str  # you can later restrict with Literal[...] to match your engine
    status: str
    exam_period: str
    attempt_no: int = Field(..., ge=1)


class ExamAttemptCreateIn(Schema):
    ref: ModuleRef
    exam_period: str = Field(..., min_length=1, max_length=16)
    attempt_no: int = Field(1, ge=1)
    kind: Optional[str] = None
    status: str


# -----------------------------
# Module replacements
# -----------------------------


class ModuleReplacementApplyIn(Schema):
    from_module_code: str = Field(..., min_length=1, max_length=64)
    to_module_code: str = Field(..., min_length=1, max_length=64)
    notes: Optional[str] = None


class ModuleReplacementOut(Schema):
    id: int
    created_at: datetime
    updated_at: datetime
    from_module_code: str
    to_module_code: str
    from_module_name_en: Optional[str] = None
    from_module_name_de: Optional[str] = None
    to_module_name_en: Optional[str] = None
    to_module_name_de: Optional[str] = None
    from_bucket_key: Optional[str] = None
    to_bucket_key: Optional[str] = None
    rule_key: Optional[str] = None
    transfer_exam_state: bool
    irreversible: bool
    is_active: bool
    notes: str = ""
    po_code: Optional[str] = None


class ModuleReplacementListOut(Schema):
    items: List[ModuleReplacementOut] = Field(default_factory=list)


class ModuleReplacementApplyOut(Schema):
    ok: bool
    message: Optional[str] = None
    replacement: Optional[ModuleReplacementOut] = None
    validation: Optional[Dict[str, Any]] = None


# -----------------------------
# Calendar imports
# -----------------------------


class CalendarEventOut(Schema):
    uid: Optional[str] = None
    summary: Optional[str] = None
    dtstart: Optional[str] = None
    dtend: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None


class CalendarImportOut(Schema):
    id: int
    filename: str
    created_at: datetime
    events: List[CalendarEventOut] = Field(default_factory=list)


class CalendarImportListOut(Schema):
    items: List[CalendarImportOut] = Field(default_factory=list)


# -----------------------------
# Student Plan UI Schema (GET /api/me/plan)
# -----------------------------

class StudentPlanProfileSnapshot(Schema):
    po_code: Optional[str] = None
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    specialization_code: Optional[str] = None
    starting_semester: Optional[str] = None
    current_semester: Optional[int] = None
    target_semesters: Optional[int] = None
    avg_cp_per_semester: Optional[int] = None
    earned_credit_points: Optional[int] = None
    required_total_credit_points: Optional[int] = None
    program_code: Optional[str] = None
    onboarding_status: Optional[str] = None
    onboarding_progress: Optional[str] = None
    matriculation_number: Optional[str] = None


class ProfileIdentityUpdateIn(Schema):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    matriculation_number: Optional[str] = None


class StudentPlanPayload(Schema):
    """
    This is the "plan schema" for the UI: one call returns
    plan items + expanded metadata dictionaries.
    """
    items: List[PlanItem] = Field(default_factory=list)

    # Expansion maps (deduplicated)
    catalog: Dict[str, CatalogModuleData] = Field(default_factory=dict)
    custom: Dict[str, CustomModuleData] = Field(default_factory=dict)

    # Optional expansion maps
    buckets: Dict[str, BucketData] = Field(default_factory=dict)

    exam_attempts: List[ExamAttemptItem] = Field(default_factory=list)

@dataclass(frozen=True)
class StudentPlanResponse(Schema):
    profile: StudentPlanProfileSnapshot
    plan: StudentPlanPayload
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "profile": self.profile.model_dump(),
            "plan": self.plan.model_dump(),
        }


# -----------------------------
# Mutations (create/update plan items)
# -----------------------------

class PlanItemCreateIn(Schema):
    """
    Create a plan item by referencing either a catalog module or a custom module.
    """
    ref: ModuleRef
    semester: int = Field(..., ge=1)
    status: Literal["planned", "passed", "failed"] = "planned"
    note: str = ""


class PlanItemUpdateIn(Schema):
    """
    Patch updates for an existing plan item.
    """
    semester: Optional[int] = Field(None, ge=1)
    status: Optional[Literal["planned", "passed", "failed"]] = None
    note: Optional[str] = None


# -----------------------------
# Custom module CRUD (optional)
# -----------------------------

class CustomModuleCreateIn(Schema):
    code: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=255)
    credit_points: int = Field(..., ge=1)
    bucket_hint: str = ""
    module_type: Optional[str] = None
    offered_in: Optional[str] = None


class CustomModuleUpdateIn(Schema):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    credit_points: Optional[int] = Field(None, ge=1)
    bucket_hint: Optional[str] = None
    module_type: Optional[str] = None
    offered_in: Optional[str] = None


class ProfileUpdateIn(Schema):
    avg_cp_per_semester: Optional[int] = Field(None, ge=1)
    target_semesters: Optional[int] = Field(None, ge=1)
    current_semester: Optional[int] = Field(None, ge=1)
    regenerate_plan: Optional[bool] = None




class CustomModuleOut(CustomModuleData):
    code: str

__all__ = [
    "ModuleRef",
    "PlanItem",
    "CatalogModuleData",
    "CustomModuleData",
    "BucketData",
    "ExamAttemptItem",
    "ExamAttemptCreateIn",
    "ModuleReplacementApplyIn",
    "ModuleReplacementOut",
    "ModuleReplacementListOut",
    "ModuleReplacementApplyOut",
    "CalendarEventOut",
    "CalendarImportOut",
    "CalendarImportListOut",
    "StudentPlanProfileSnapshot",
    "StudentPlanPayload",
    "StudentPlanResponse",
    "PlanItemCreateIn",
    "PlanItemUpdateIn",
    "CustomModuleCreateIn",
    "CustomModuleUpdateIn",
    "ProfileUpdateIn",
    "ProfileIdentityUpdateIn",
    "CustomModuleOut",
]
