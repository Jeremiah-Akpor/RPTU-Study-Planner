from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from apps.rules.models import ExamRule
from .helper import ExamContext, _violation, exam_modes_for_module


def _eval_max_attempts(
    rule: ExamRule, modules: List[Dict[str, Any]], ctx: "ExamContext"
) -> List[Dict[str, Any]]:
    """
    Params expected (minimal):
      - max_attempts: int (default 3)
      - count_written: bool (default True)
      - count_oral: bool (default True)

    Counting rules:
      - counts_by_mod already counts statuses: passed|failed|missed_deadline|no_show
      - module.exams_mode gates whether written/oral should be counted
        (if module_modes empty -> do not gate)
    """
    params = rule.params_jsonb or {}
    max_attempts = int(params.get("max_attempts", 3))
    count_written = bool(params.get("count_written", True))
    count_oral = bool(params.get("count_oral", True))

    out: List[Dict[str, Any]] = []

    for module in modules:
        code = module.get("module_code")
        if not code:
            continue

        module_modes = exam_modes_for_module(module.get("exams_mode"))
        counts = ctx.counts_by_mod.get(code, {"written": 0, "oral": 0})

        attempts = 0
        if count_written and (not module_modes or "written" in module_modes):
            attempts += int(counts.get("written", 0))
        if count_oral and (not module_modes or "oral" in module_modes):
            attempts += int(counts.get("oral", 0))

        if attempts > max_attempts:
            payload = {
                "module_code": code,
                "attempts": attempts,
                "max_attempts": max_attempts,
                "exams_mode": module.get("exams_mode"),
            }
            out.append(
                _violation(
                    rule,
                    module_code=code,
                    fallback=(
                        f"Exceeded maximum attempts ({attempts}/{max_attempts}) for {code}."
                    ),
                    ctx=payload,
                )
            )

    return out

__all__ = ["_eval_max_attempts"]