from typing import Any, Dict, List, Optional
from ninja import Router, Schema, Field

# -----------------------------
# Request / response schemas
# -----------------------------
    

class ExamAttemptIn(Schema):
    """
    Backward compatible attempt schema.
    - module_code: catalog Module.code
    - kind: can be 'written'/'oral'/'supplementary' OR catalog-like 'WRITTEN'/'ORAL'
    - status: passed|failed|no_show|withdrawn|missed_deadline
    - exam_period: e.g. '2024W'
    """
    module_code: str
    kind: str
    status: str
    exam_period: Optional[str] = None
    grade: Optional[float] = None
    attempt_no: Optional[int] = None
    



class PlanIn(Schema):
    buckets: List[str] = Field(default_factory=list)
    modules: List[str] = Field(default_factory=list)
    exam_attempts: List[ExamAttemptIn] = Field(default_factory=list)
    exam_periods: List[str] = Field(default_factory=list)


class ValidateRequest(Schema):
    po_code: str
    plan: PlanIn
    enforce_total_cp: bool | None = None


class ValidateResponse(Schema):
    status: str
    passed: bool
    ok: bool
    has_warnings: bool
    metrics: Dict[str, Any]
    constraints: List[Dict[str, Any]]
    violations: List[Dict[str, Any]]
    summary: Dict[str, int]


__all__ = [
    "Module",
    "BucketIn",
    "ExamAttemptIn",
    "PlanIn",
    "ValidateRequest",
    "ValidateResponse",
]
