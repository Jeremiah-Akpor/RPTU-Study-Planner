from typing import Any, Dict, List, Optional
from ninja import Schema, Field







# -----------------------------
# Response Schemas
# -----------------------------
class MetricOut(Schema):
    code: str
    title: Optional[str] = None
    metric_type: str

    # raw configs
    selector_jsonb: Optional[Dict[str, Any]] = None
    selector_params: Optional[Dict[str, Any]] = None
    bucket_key: Optional[str] = None
    bucket_type: Optional[str] = None
    bucket_purpose: Optional[str] = None
    parent_bucket: Optional[str] = None
    aggregation: Optional[str] = None
    value_field: Optional[str] = None
    distinct: Optional[bool] = None
    round_to: Optional[int] = None


class ConstraintOut(Schema):
    key: str
    severity: str
    sort_order: int = 0
    message_template_de: Optional[str] = None
    message_template_en: Optional[str] = None

    # raw config
    expr_jsonb: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class ExamRuleOut(Schema):
    key: str
    title: Optional[str] = None
    severity: str
    kind: str
    is_active: bool
    sort_order: int = 0
    message_template_de: Optional[str] = None
    message_template_en: Optional[str] = None


    # generic scope (if you still have them for non-replacement kinds)
    bucket_key: Optional[str] = None
    specialization_key: Optional[str] = None

    # replacement buckets (new)
    replacement_from_bucket_key: Optional[str] = None
    replacement_to_bucket_key: Optional[str] = None

    # params
    params_jsonb: Optional[Dict[str, Any]] = None


class RulesetRulesResponse(Schema):
    ok: bool
    status: str  # "pass" | "fail"
    po_code: str
    required_total_credit_points: Optional[int] = None
    metrics: List[MetricOut] = Field(default_factory=list)
    constraints: List[ConstraintOut] = Field(default_factory=list)
    exam_rules: List[ExamRuleOut] = Field(default_factory=list)
    summary: Dict[str, int] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)

class RulesetRulesRequest(Schema):
    po_code: str
