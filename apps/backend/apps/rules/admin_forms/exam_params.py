# apps/backend/apps/rules/services/exam_params.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from django.utils.translation import gettext_lazy as _

from apps.rules.models.exam_rule import ExamRuleKind


# ---------------------------------------------------------------------
# Public error structure (mirrors constraint_expr style: collect errors)
# ---------------------------------------------------------------------
@dataclass(frozen=True)
class ExamParamError:
    field: str
    message: str


def _to_int(v: Any, default: int) -> int:
    try:
        if v is None or v == "":
            return default
        if isinstance(v, bool):
            return default
        return int(v)
    except (ValueError, TypeError):
        return default


def _to_bool(v: Any, default: bool) -> bool:
    if v is None or v == "":
        return default
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("1", "true", "yes", "y", "on"):
            return True
        if s in ("0", "false", "no", "n", "off"):
            return False
    return default


def _to_str(v: Any, default: str = "") -> str:
    if v is None:
        return default
    return str(v)


def _ensure_dict(val: Any) -> Dict[str, Any]:
    return val if isinstance(val, dict) else {}


# ---------------------------------------------------------------------
# Exam Rule Parameter Contracts (Kind-based)
# ---------------------------------------------------------------------
def default_exam_params(kind: str) -> Dict[str, Any]:
    """
    Defaults used when creating a new rule or when params_jsonb is missing.
    Keep these conservative and PO-agnostic.
    """
    if kind == ExamRuleKind.MAX_ATTEMPTS:
        return {
            "max_attempts": 3,
            "count_written": True,
            "count_oral": True,
            "missed_deadline_counts_as_fail": True,
        }

    if kind == ExamRuleKind.RETAKE_DEADLINE:
        return {
            "within_periods_first_retake": 2,
            "within_periods_second_retake": 4,
            "missed_deadline_counts_as_fail": True,
        }

    # if kind == ExamRuleKind.MISSED_DEADLINE:
    #     return {
    #         "enabled": True,
    #         "applies_to": "all",  # "all" | "first_retake" | "second_retake"
    #     }

    # if kind == ExamRuleKind.ORAL_SUPPLEMENTARY:
    #     return {
    #         "requires_written_fail": True,
    #         "requires_attempt_number": 3,
    #         "max_grade_after": "4.0",
    #         "from_grade": "5.0",
    #         "to_grade": "4.0",
    #     }

    if kind == ExamRuleKind.REPLACEMENT:
        return {
            "transfer_exam_state": True,
            "requires_approval": True,
            "irreversible": True,
        }

    return {}


def normalize_exam_params(kind: str, raw: Any) -> Dict[str, Any]:
    """
    Normalize user-provided params_jsonb into a stable dict with correct types.
    Never throws: returns best-effort normalized dict.
    """
    src = _ensure_dict(raw)
    base = default_exam_params(kind).copy()

    if kind == ExamRuleKind.MAX_ATTEMPTS:
        base["max_attempts"] = _to_int(src.get("max_attempts"), base["max_attempts"])
        base["count_written"] = _to_bool(src.get("count_written"), base["count_written"])
        base["count_oral"] = _to_bool(src.get("count_oral"), base["count_oral"])
        base["missed_deadline_counts_as_fail"] = _to_bool(
            src.get("missed_deadline_counts_as_fail"),
            base["missed_deadline_counts_as_fail"],
        )
        return base

    if kind == ExamRuleKind.RETAKE_DEADLINE:
        base["within_periods_first_retake"] = _to_int(
            src.get("within_periods_first_retake"),
            base["within_periods_first_retake"],
        )
        base["within_periods_second_retake"] = _to_int(
            src.get("within_periods_second_retake"),
            base["within_periods_second_retake"],
        )
        base["missed_deadline_counts_as_fail"] = _to_bool(
            src.get("missed_deadline_counts_as_fail"),
            base["missed_deadline_counts_as_fail"],
        )
        return base

    # if kind == ExamRuleKind.MISSED_DEADLINE:
    #     base["enabled"] = _to_bool(src.get("enabled"), base["enabled"])
    #     base["applies_to"] = _to_str(src.get("applies_to"), base["applies_to"])
    #     return base

    # if kind == ExamRuleKind.ORAL_SUPPLEMENTARY:
    #     base["requires_written_fail"] = _to_bool(
    #         src.get("requires_written_fail"),
    #         base["requires_written_fail"],
    #     )
    #     base["requires_attempt_number"] = _to_int(
    #         src.get("requires_attempt_number"),
    #         base["requires_attempt_number"],
    #     )
    #     base["max_grade_after"] = _to_str(src.get("max_grade_after"), base["max_grade_after"])
    #     base["from_grade"] = _to_str(src.get("from_grade"), base["from_grade"])
    #     base["to_grade"] = _to_str(src.get("to_grade"), base["to_grade"])
    #     return base

    if kind == ExamRuleKind.REPLACEMENT:
        base["transfer_exam_state"] = _to_bool(
            src.get("transfer_exam_state"),
            base["transfer_exam_state"],
        )
        base["requires_approval"] = _to_bool(
            src.get("requires_approval"),
            base["requires_approval"],
        )
        base["irreversible"] = _to_bool(
            src.get("irreversible"),
            base["irreversible"],
        )
        return base


    # Unknown kinds: keep raw dict but ensure it's a dict
    return src


def validate_exam_params(kind: str, params: Any) -> List[ExamParamError]:
    """
    Validate normalized params. Returns a list of user-facing field errors.
    Never raises.
    """
    p = normalize_exam_params(kind, params)
    errors: List[ExamParamError] = []

    if kind == ExamRuleKind.MAX_ATTEMPTS:
        if p["max_attempts"] < 1:
            errors.append(ExamParamError("max_attempts", _("Must be at least 1.")))

        if not p["count_written"] and not p["count_oral"]:
            errors.append(
                ExamParamError(
                    "count_written",
                    _("Select at least one exam type (written/oral)."),
                )
            )
            errors.append(
                ExamParamError(
                    "count_oral",
                    _("Select at least one exam type (written/oral)."),
                )
            )

    elif kind == ExamRuleKind.RETAKE_DEADLINE:
        if p["within_periods_first_retake"] < 1:
            errors.append(
                ExamParamError(
                    "within_periods_first_retake",
                    _("Must be at least 1 exam period."),
                )
            )
        if p["within_periods_second_retake"] < p["within_periods_first_retake"]:
            errors.append(
                ExamParamError(
                    "within_periods_second_retake",
                    _("Must be >= first retake deadline."),
                )
            )

    # elif kind == ExamRuleKind.MISSED_DEADLINE:
    #     allowed = {"all", "first_retake", "second_retake"}
    #     if p["applies_to"] not in allowed:
    #         errors.append(
    #             ExamParamError(
    #                 "applies_to",
    #                 _("Must be one of: all, first_retake, second_retake."),
    #             )
    #         )

    # elif kind == ExamRuleKind.ORAL_SUPPLEMENTARY:
    #     if p["requires_attempt_number"] < 1:
    #         errors.append(ExamParamError("requires_attempt_number", _("Must be at least 1.")))

    #     for f in ("from_grade", "to_grade", "max_grade_after"):
    #         if not _to_str(p.get(f), "").strip():
    #             errors.append(ExamParamError(f, _("This field is required.")))

    elif kind == ExamRuleKind.REPLACEMENT:
        pass

    return errors


def exam_params_ui_schema(kind: str) -> Dict[str, Any]:
    """
    Returns a small schema that the JS editor can use to render fields.
    """
    if kind == ExamRuleKind.MAX_ATTEMPTS:
        return {
            "title": "Max attempts",
            "fields": [
                {"key": "max_attempts", "type": "int", "label": _("Max attempts"), "min": 1},
                {"key": "count_written", "type": "bool", "label": _("Count written exams")},
                {"key": "count_oral", "type": "bool", "label": _("Count oral exams")},
                {
                    "key": "missed_deadline_counts_as_fail",
                    "type": "bool",
                    "label": _("Missed deadline counts as fail"),
                },
            ],
        }

    if kind == ExamRuleKind.RETAKE_DEADLINE:
        return {
            "title": "Retake deadlines",
            "fields": [
                {
                    "key": "within_periods_first_retake",
                    "type": "int",
                    "label": _("First retake within (periods)"),
                    "min": 1,
                },
                {
                    "key": "within_periods_second_retake",
                    "type": "int",
                    "label": _("Second retake within (periods)"),
                    "min": 1,
                },
                {
                    "key": "missed_deadline_counts_as_fail",
                    "type": "bool",
                    "label": _("Missed deadline counts as fail"),
                },
            ],
        }

    # if kind == ExamRuleKind.MISSED_DEADLINE:
    #     return {
    #         "title": "Missed deadline",
    #         "fields": [
    #             {"key": "enabled", "type": "bool", "label": _("Enabled")},
    #             {
    #                 "key": "applies_to",
    #                 "type": "select",
    #                 "label": _("Applies to"),
    #                 "choices": [
    #                     {"value": "all", "label": _("All")},
    #                     {"value": "first_retake", "label": _("First retake")},
    #                     {"value": "second_retake", "label": _("Second retake")},
    #                 ],
    #             },
    #         ],
    #     }

    # if kind == ExamRuleKind.ORAL_SUPPLEMENTARY:
    #     return {
    #         "title": "Oral supplementary exam",
    #         "fields": [
    #             {"key": "requires_written_fail", "type": "bool", "label": _("Requires written exam fail")},
    #             {"key": "requires_attempt_number", "type": "int", "label": _("Requires attempt number"), "min": 1},
    #             {"key": "from_grade", "type": "text", "label": _("From grade")},
    #             {"key": "to_grade", "type": "text", "label": _("To grade")},
    #             {"key": "max_grade_after", "type": "text", "label": _("Max grade after oral")},
    #         ],
    #     }

    if kind == ExamRuleKind.REPLACEMENT:
        return {
            "title": _("Replacement rules"),
            "fields": [
                {
                    "key": "transfer_exam_state",
                    "type": "bool",
                    "label": _("Transfer exam attempts/state to the new module"),
                },
                {"key": "requires_approval", "type": "bool", "label": _("Requires approval")},
                {"key": "irreversible", "type": "bool", "label": _("Irreversible")},
            ],
        }


    return {"title": _("Exam rule parameters"), "fields": []}


__all__ = [
    "ExamParamError",
    "default_exam_params",
    "normalize_exam_params",
    "validate_exam_params",
    "exam_params_ui_schema",
]
