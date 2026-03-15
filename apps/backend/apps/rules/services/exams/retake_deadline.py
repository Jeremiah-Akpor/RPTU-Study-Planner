# apps/backend/apps/rules/services/exams/retake_deadline.py
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from apps.rules.models import ExamRule

from .helper import ExamContext, _violation  # keep result shape consistent


_FAIL_STATUSES = {"failed", "missed_deadline", "no_show"}
_ATTEMPT_KINDS = {"written", "oral"}


def _period_index(ctx: ExamContext, period: Optional[str]) -> Optional[int]:
    if not period:
        return None
    return ctx.period_idx.get(str(period))


def _sort_key(ctx: ExamContext, attempt: Dict[str, Any]) -> Tuple[int, int]:
    """
    Deterministic ordering:
      1) by exam_period index (unknown -> huge)
      2) by attempt_no if present
    """
    p = attempt.get("exam_period")
    i = _period_index(ctx, p)
    if i is None:
        i = 10**9
    try:
        n = int(attempt.get("attempt_no") or 0)
    except Exception:
        n = 0
    return (i, n)


def _module_now_period_idx(ctx: ExamContext) -> Optional[int]:
    """
    We don't have an explicit "current period" in the payload.
    Convention: treat the last entry of plan["exam_periods"] as "now".
    """
    if not ctx.period_idx:
        return None
    # period_idx preserves order via enumeration of exam_periods
    return max(ctx.period_idx.values())


def _first_fail_period_idx(ctx: ExamContext, attempts: List[Dict[str, Any]]) -> Optional[int]:
    for a in attempts:
        status = (a.get("status") or "").lower().strip()
        if status in _FAIL_STATUSES:
            return _period_index(ctx, a.get("exam_period"))
    return None


def _nth_attempt_period_idx(
    ctx: ExamContext, attempts: List[Dict[str, Any]], *, n: int
) -> Optional[int]:
    """
    Return exam_period index of nth attempt (1-based) if available & known.
    Attempts must already be sorted chronologically.
    """
    if n <= 0 or len(attempts) < n:
        return None
    return _period_index(ctx, attempts[n - 1].get("exam_period"))


def _latest_allowed_idx(first_fail_idx: int, within_periods: int) -> int:
    # "within N exam periods" interpreted as: must be taken at index <= first_fail_idx + within_periods
    return first_fail_idx + int(within_periods)


def _eval_retake_deadline(rule: ExamRule, modules: List[Dict[str, Any]], ctx: ExamContext) -> List[Dict[str, Any]]:
    """
    ExamRuleKind.RETAKE_DEADLINE

    Params contract (from your exam_params.py):
      {
        "within_periods_first_retake": 2,
        "within_periods_second_retake": 4,
        "missed_deadline_counts_as_fail": True,
      }

    Interpretation (implementation):
      - Find the first failing attempt's exam period (index) per module.
      - Attempt #2 (first retake) must be within `within_periods_first_retake` periods from first fail.
      - Attempt #3 (second retake) must be within `within_periods_second_retake` periods from first fail.
      - If an attempt is missing and "now" (last exam period in payload) is beyond the deadline,
        emit a violation (and annotate counts_as_fail in context).
      - If exam_period is missing/unknown, the check is skipped for that attempt.
    """
    params = rule.params_jsonb or {}

    within_1 = int(params.get("within_periods_first_retake", 2))
    within_2 = int(params.get("within_periods_second_retake", 4))
    counts_as_fail = bool(params.get("missed_deadline_counts_as_fail", True))

    now_idx = _module_now_period_idx(ctx)

    out: List[Dict[str, Any]] = []

    for m in modules:
        code = (m.get("module_code") or "").strip()
        if not code:
            continue

        raw_attempts = ctx.attempts_by_mod.get(code, [])
        if not raw_attempts:
            continue

        # Filter to meaningful attempts only (written/oral). Keep others out of deadline logic.
        attempts = []
        for a in raw_attempts:
            kind = (a.get("kind") or "").lower().strip()
            if kind in _ATTEMPT_KINDS:
                attempts.append(a)

        if not attempts:
            continue

        attempts.sort(key=lambda a: _sort_key(ctx, a))

        first_fail_idx = _first_fail_period_idx(ctx, attempts)
        if first_fail_idx is None:
            # no known failing attempt period => can't evaluate deadlines
            continue

        # Deadlines relative to first fail
        deadline_1 = _latest_allowed_idx(first_fail_idx, within_1)  # for attempt #2
        deadline_2 = _latest_allowed_idx(first_fail_idx, within_2)  # for attempt #3

        # Attempt #2 deadline check
        a2_idx = _nth_attempt_period_idx(ctx, attempts, n=2)
        if a2_idx is not None:
            if a2_idx > deadline_1:
                ctx_payload = {
                    "module_code": code,
                    "which": "first_retake",
                    "attempt_no": 2,
                    "first_fail_period_idx": first_fail_idx,
                    "attempt_period_idx": a2_idx,
                    "deadline_period_idx": deadline_1,
                    "within_periods": within_1,
                    "missed_deadline_counts_as_fail": counts_as_fail,
                }
                out.append(
                    _violation(
                        rule,
                        module_code=code,
                        fallback=f"Retake deadline missed for {code} (attempt #2 after allowed window).",
                        ctx=ctx_payload,
                    )
                )
        else:
            # missing attempt #2: only flag if "now" is beyond deadline_1
            if now_idx is not None and now_idx > deadline_1:
                ctx_payload = {
                    "module_code": code,
                    "which": "first_retake",
                    "attempt_no": 2,
                    "first_fail_period_idx": first_fail_idx,
                    "attempt_period_idx": None,
                    "deadline_period_idx": deadline_1,
                    "within_periods": within_1,
                    "now_period_idx": now_idx,
                    "missed_deadline_counts_as_fail": counts_as_fail,
                }
                out.append(
                    _violation(
                        rule,
                        module_code=code,
                        fallback=f"Retake deadline missed for {code} (attempt #2 not taken within allowed window).",
                        ctx=ctx_payload,
                    )
                )

        # Attempt #3 deadline check
        a3_idx = _nth_attempt_period_idx(ctx, attempts, n=3)
        if a3_idx is not None:
            if a3_idx > deadline_2:
                ctx_payload = {
                    "module_code": code,
                    "which": "second_retake",
                    "attempt_no": 3,
                    "first_fail_period_idx": first_fail_idx,
                    "attempt_period_idx": a3_idx,
                    "deadline_period_idx": deadline_2,
                    "within_periods": within_2,
                    "missed_deadline_counts_as_fail": counts_as_fail,
                }
                out.append(
                    _violation(
                        rule,
                        module_code=code,
                        fallback=f"Retake deadline missed for {code} (attempt #3 after allowed window).",
                        ctx=ctx_payload,
                    )
                )
        else:
            # missing attempt #3: only flag if "now" is beyond deadline_2
            if now_idx is not None and now_idx > deadline_2:
                ctx_payload = {
                    "module_code": code,
                    "which": "second_retake",
                    "attempt_no": 3,
                    "first_fail_period_idx": first_fail_idx,
                    "attempt_period_idx": None,
                    "deadline_period_idx": deadline_2,
                    "within_periods": within_2,
                    "now_period_idx": now_idx,
                    "missed_deadline_counts_as_fail": counts_as_fail,
                }
                out.append(
                    _violation(
                        rule,
                        module_code=code,
                        fallback=f"Retake deadline missed for {code} (attempt #3 not taken within allowed window).",
                        ctx=ctx_payload,
                    )
                )

    return out


__all__ = ["_eval_retake_deadline"]