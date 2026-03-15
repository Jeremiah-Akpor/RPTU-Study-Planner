from apps.rules.models import ExamRule
from django.utils.translation import get_language
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Set
from dataclasses import dataclass

# ============================================================
# Context (built once per validate_plan call)
# ============================================================


@dataclass(frozen=True)
class ExamContext:
    modules: List[Dict[str, Any]]
    mods_by_code: Dict[str, Dict[str, Any]]

    # scoping indexes
    by_bucket_ancestor: Dict[str, List[Dict[str, Any]]]
    by_specialization: Dict[str, List[Dict[str, Any]]]

    # attempts indexes
    attempts_by_mod: Dict[str, List[Dict[str, Any]]]
    counts_by_mod: Dict[str, Dict[str, int]]

    # exam period index for deadline-based rules
    period_idx: Dict[str, int]
    
    
# ============================================================
# Helpers: result formatting
# ============================================================
def _render_message(rule: ExamRule, ctx: Dict[str, Any], fallback: str) -> str:
    lang = (get_language() or "").lower()
    if lang.startswith("de"):
        tpl = (rule.message_template_de or "").strip()
    elif lang.startswith("en"):
        tpl = (rule.message_template_en or "").strip()
    else:
        tpl = (rule.message_template_en or "").strip()
    if not tpl:
        return fallback
    try:
        return tpl.format(**ctx)
    except Exception:
        return fallback

def _violation(
    rule: ExamRule, *, module_code: Optional[str], fallback: str, ctx: Dict[str, Any]
) -> Dict[str, Any]:
    return {
        "key": rule.key,
        "kind": rule.kind,
        "severity": rule.severity,
        "passed": False,
        "message": _render_message(rule, ctx, fallback),
        "module_code": module_code,
        "context": ctx,
    }


# ============================================================
# Helpers: catalog exam mode -> logical modes
# ============================================================

def exam_modes_for_module(exams_mode: Optional[str]) -> Set[str]:
    """
    Map catalog Module.exams_mode into:
      {"written"} or {"oral"} or {"written","oral"} or {"other"} or empty
    """
    if not exams_mode:
        return set()

    m = str(exams_mode).strip().upper()

    if m == "WRITTEN":
        return {"written"}
    if m == "ORAL":
        return {"oral"}
    if m in ("WRITTEN/ORAL", "WRITTEN_ORAL"):
        return {"written", "oral"}
    if m in ("PRESENTATION", "REPORT", "PRACTICAL", "PORTFOLIO", "OTHER"):
        return {"other"}
    if m == "NONE":
        return set()

    return {"other"}
