from typing import Optional

from django.core.exceptions import ObjectDoesNotExist
from ninja import Query, Router

from apps.catalog.models import POVersion, Bucket, Specialization, PoBucket
from apps.rules.models import PoRuleSet, Metric, Constraint, ExamRule, ExamRuleKind
from .schemas import RulesetRulesResponse, RulesetRulesRequest
from ninja.errors import HttpError
from apps.core.methods import _get_active_ruleset, _get_active_po_version

# -----------------------------
# Logging setup
# -----------------------------
import logging

logger = logging.getLogger(__name__)
# -----------------------------


router = Router()


# -----------------------------
# Helpers
# -----------------------------



# -----------------------------
# Endpoint
# -----------------------------
@router.post("/", response=RulesetRulesResponse)
def get_rules_by_po(request, payload: RulesetRulesRequest ):
    po_code = (payload.po_code or "").strip()

    logger.info("get_rules_by_po: request received po_code=%s", po_code)

    # --------------------------
    # Input validation
    # --------------------------
    if not po_code:
        logger.warning("get_rules_by_po: missing po_code")
        raise HttpError(
            400,
            {
                "ok": False,
                "status": "fail",
                "po_code": "",
                "errors": ["po_code is required."],
                "summary": {"metrics": 0, "constraints": 0, "exam_rules": 0},
            },
        )

    # --------------------------
    # Load PO version
    # --------------------------
    
    po = _get_active_po_version(po_code=po_code)
    if not po:
        logger.warning(
            "get_rules_by_po: POVersion not found po_code=%s",
            po_code,
        )
        raise HttpError(
            404,
            {
                "ok": False,
                "status": "fail",
                "po_code": po_code,
                "errors": [f"POVersion not found for code={po_code}"],
                "summary": {"metrics": 0, "constraints": 0, "exam_rules": 0},
            },
        )

    # --------------------------
    # Active ruleset
    # --------------------------
    ruleset = _get_active_ruleset(po_code=po_code)
    if not ruleset:
        logger.warning(
            "get_rules_by_po: no active ruleset po_code=%s",
            po_code,
        )
        raise HttpError(
            404,
            {
                "ok": False,
                "status": "fail",
                "po_code": po_code,
                "errors": [f"No PoRuleSet found for PO {po_code}"],
                "summary": {"metrics": 0, "constraints": 0, "exam_rules": 0},
            },
        )

    logger.debug(
        "get_rules_by_po: ruleset loaded ruleset_id=%s",
        ruleset.id,
    )

    # --------------------------
    # Query rules
    # --------------------------
    try:
        metrics_qs = Metric.objects.filter(ruleset=ruleset).order_by("id")
        constraints_qs = Constraint.objects.filter(ruleset=ruleset).order_by("id")
        exam_rules_qs = (
            ExamRule.objects.filter(ruleset=ruleset)
            .select_related(
                "bucket",
                "specialization",
                "replacement_from_bucket",
                "replacement_to_bucket",
            )
            .order_by("sort_order", "id")
        )
    except Exception:
        logger.exception(
            "get_rules_by_po: failed to load rules po_code=%s ruleset_id=%s",
            po_code,
            ruleset.id,
        )
        raise

    metrics_count = metrics_qs.count()
    constraints_count = constraints_qs.count()
    exam_rules_count = exam_rules_qs.count()

    logger.debug(
        "get_rules_by_po: rules loaded ruleset_id=%s metrics=%s constraints=%s exam_rules=%s",
        ruleset.id,
        metrics_count,
        constraints_count,
        exam_rules_count,
    )

    # --------------------------
    # Build response
    # --------------------------
    metric_payload = []
    for m in metrics_qs:
        bucket_key = (
            Bucket.objects.filter(id=m.bucket_id).values_list("key", flat=True).first()
            if m.bucket_id
            else None
        )
        bucket_type = None
        bucket_purpose = None
        parent_bucket = None
        if bucket_key:
            row = (
                PoBucket.objects
                .filter(bucket__key=bucket_key)
                .values("bucket_type", "purpose", "parent")
                .first()
            )

            if row:
                bucket_type = row["bucket_type"]
                bucket_purpose = row["purpose"]
                parent_bucket = (
                    Bucket.objects.filter(id=row["parent"]).values_list("key", flat=True).first()
                    if row["parent"]
                    else None
                )
            else:
                bucket_type = bucket_purpose = parent_bucket = None

        metric_payload.append(
            {
                "code": m.code,
                "title": m.title,
                "metric_type": m.metric_type,
                "selector_jsonb": m.selector_jsonb,
                "selector_params": m.selector_params,
                "bucket_key": bucket_key,
                "bucket_type": bucket_type,
                "parent_bucket": parent_bucket,
                "bucket_purpose": bucket_purpose,
                "aggregation": m.aggregation,
                "value_field": m.value_field,
                "distinct": m.distinct,
                "round_to": m.round_to,
            }
        )

    exam_rule_payload = []
    for er in exam_rules_qs:
        if er.kind == ExamRuleKind.REPLACEMENT:
        
            replacement_from_bucket_key = (
                Bucket.objects.filter(id=er.replacement_from_bucket_id)
                .values_list("key", flat=True)
                .first()
                if er.replacement_from_bucket_id
                else None
            )
            replacement_to_bucket_key = (
                Bucket.objects.filter(id=er.replacement_to_bucket_id)
                .values_list("key", flat=True)
                .first()
                if er.replacement_to_bucket_id
                else None
            )
            exam_rule_payload.append(
                {
                    "key": er.key,
                    "title": er.title,
                    "severity": er.severity,
                    "kind": er.kind,
                    "is_active": er.is_active,
                    "sort_order": er.sort_order,
                    "message_template_de": er.message_template_de,
                    "message_template_en": er.message_template_en,
                    "bucket_key": "",
                    "specialization_key": "",
                    "replacement_from_bucket_key": replacement_from_bucket_key,
                    "replacement_to_bucket_key": replacement_to_bucket_key,
                    "params_jsonb": er.params_jsonb,
                }
            )
        else:
            bucket_key = (
                Bucket.objects.filter(id=er.bucket_id).values_list("key", flat=True).first()
                if er.bucket_id
                else None
            )
            specialization_key = (
                Specialization.objects.filter(id=er.specialization_id)
                .values_list("key", flat=True)
                .first()
                if er.specialization_id
                else None
            )
            exam_rule_payload.append(
                {
                    "key": er.key,
                    "title": er.title,
                    "severity": er.severity,
                    "kind": er.kind,
                    "is_active": er.is_active,
                    "sort_order": er.sort_order,
                    "message_template_de": er.message_template_de,
                    "message_template_en": er.message_template_en,
                    "bucket_key": bucket_key,
                    "specialization_key": specialization_key,
                    "replacement_from_bucket_key": "",
                    "replacement_to_bucket_key": "",
                    "params_jsonb": er.params_jsonb,
                }
            )

    logger.info(
        "get_rules_by_po: success po_code=%s ruleset_id=%s",
        po_code,
        ruleset.id,
    )

    return {
        "ok": True,
        "status": "pass",
        "po_code": po_code,
        "required_total_credit_points": ruleset.required_total_credit_points,
        "metrics": metric_payload,
        "constraints": list(
            constraints_qs.values(
                "key",
                "severity",
                "message_template_de",
                "message_template_en",
                "expr_jsonb",
                "notes",
            )
        ),
        "exam_rules": exam_rule_payload,
        "summary": {
            "metrics": metrics_count,
            "constraints": constraints_count,
            "exam_rules": exam_rules_count,
        },
        "errors": [],
    }
