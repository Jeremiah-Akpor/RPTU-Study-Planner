from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set
from collections import defaultdict


from apps.catalog.models import PoBucket, Module, SpecModule
from .exams_attempt import ExamAttempt
from .profile import StudentProfile
from .custom_module import CustomModule
from .planned_module import PlannedModule, StudentBucketModule
from typing import TYPE_CHECKING
from apps.core.methods import get_module_bucket, get_parent_bucket
from apps.core.methods import _get_active_ruleset
from apps.rules.models import ExamRuleKind

if TYPE_CHECKING:
    from apps.student.api.schemas import (
        BucketData,
        CatalogModuleData,
        CustomModuleData,
        ExamAttemptItem,
        PlanItem,
        StudentPlanResponse,
    )


@dataclass(frozen=True)
class ValidationPayload:
    po_code: str
    plan: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {"po_code": self.po_code, "plan": self.plan}


def _bucket_ancestors_by_key(po_version) -> Dict[str, Set[str]]:
    qs = (
        PoBucket.objects.filter(po_version=po_version)
        .select_related("parent", "parent__bucket", "bucket")
    )
    by_key = {b.bucket.key: b for b in qs}
    memo: Dict[str, Set[str]] = {}

    def ancestors(key: str) -> Set[str]:
        if key in memo:
            return memo[key]
        out: Set[str] = set()
        cur = by_key.get(key)
        while cur is not None:
            out.add(cur.bucket.key)
            cur = cur.parent
        memo[key] = out
        return out

    for key in by_key.keys():
        ancestors(key)

    return memo


def _rule_max_attempts(rule) -> int:
    params = rule.params_jsonb or {}
    return int(params.get("max_attempts", 3))


def _pick_max_attempts_rule(
    *,
    bucket_key: Optional[str],
    specialization_keys: Set[str],
    rules: List[Any],
    bucket_ancestors: Dict[str, Set[str]],
):
    matches = []
    for rule in rules:
        if rule.bucket_id:
            if not bucket_key:
                continue
            ancestors = bucket_ancestors.get(bucket_key, {bucket_key})
            if rule.bucket.bucket.key not in ancestors:
                continue
        if rule.specialization_id:
            if rule.specialization.key not in specialization_keys:
                continue
        matches.append(rule)

    if not matches:
        return None

    def specificity(r) -> int:
        return int(bool(r.bucket_id)) + int(bool(r.specialization_id))

    max_spec = max(specificity(r) for r in matches)
    scoped = [r for r in matches if specificity(r) == max_spec]
    return min(scoped, key=lambda r: (_rule_max_attempts(r), r.sort_order, r.id))


def _count_attempts_for_rule(
    *,
    rule,
    counts: Dict[str, int],
    exams_mode: Optional[str],
) -> int:
    if not rule:
        return int(counts.get("written", 0)) + int(counts.get("oral", 0))

    from apps.rules.services.exams.helper import exam_modes_for_module

    params = rule.params_jsonb or {}
    count_written = bool(params.get("count_written", True))
    count_oral = bool(params.get("count_oral", True))
    module_modes = exam_modes_for_module(exams_mode)

    attempts = 0
    if count_written and (not module_modes or "written" in module_modes):
        attempts += int(counts.get("written", 0))
    if count_oral and (not module_modes or "oral" in module_modes):
        attempts += int(counts.get("oral", 0))
    return attempts


def _semester_is_winter(semester: int, start_is_winter: bool) -> bool:
    if start_is_winter:
        return semester % 2 == 1
    return semester % 2 == 0


def _valid_semesters_for_offered_in(
    offered_in: Optional[str],
    *,
    target_semesters: int,
    start_is_winter: bool,
) -> List[int]:
    offered = (offered_in or "WS/SS").strip().upper()
    if offered not in {"WS", "SS", "WS/SS"}:
        offered = "WS/SS"

    if offered == "WS/SS":
        return list(range(1, target_semesters + 1))

    is_winter = offered == "WS"
    return [
        sem
        for sem in range(1, target_semesters + 1)
        if _semester_is_winter(sem, start_is_winter) == is_winter
    ]


def regenerate_semester_plan(profile: StudentProfile) -> None:
    target_semesters = profile.target_semesters or 6
    if target_semesters <= 0:
        return

    start = (profile.starting_semester or "").strip().upper()
    start_is_winter = start.endswith("W") or start.endswith("WS")

    avg_cp = profile.avg_cp_per_semester or 0
    shift_window = 2 if avg_cp > 0 else 1

    def _valid_semesters_for_item(
        offered_in: Optional[str],
        admin_semester: Optional[int],
    ) -> List[int]:
        base = _valid_semesters_for_offered_in(
            offered_in,
            target_semesters=target_semesters,
            start_is_winter=start_is_winter,
        )
        if not admin_semester or shift_window <= 0:
            return base

        low = max(1, admin_semester - shift_window)
        high = min(target_semesters, admin_semester + shift_window)
        scoped = [sem for sem in base if low <= sem <= high]
        return scoped or base

    planned_catalog = list(
        PlannedModule.objects.filter(student=profile, module__isnull=False)
        .select_related("module")
    )
    planned_codes = {pm.module.code for pm in planned_catalog}

    locked_cp_by_semester: Dict[int, int] = {
        sem: 0 for sem in range(1, target_semesters + 1)
    }
    locked_total_cp = 0
    assignable: List[Dict[str, Any]] = []

    for pm in planned_catalog:
        sem = max(1, min(pm.semester, target_semesters))
        module_type = (pm.module.type or "").upper()
        status = (pm.status or "").lower()
        if module_type == "THESIS":
            valid = _valid_semesters_for_offered_in(
                pm.module.offered_in,
                target_semesters=target_semesters,
                start_is_winter=start_is_winter,
            )
            sem = max(valid) if valid else target_semesters
        if sem != pm.semester:
            pm.semester = sem
            pm.save(update_fields=["semester"])

        if module_type == "THESIS" or status != "planned":
            cp = int(pm.module.credit_points or 0)
            locked_cp_by_semester[sem] += cp
            locked_total_cp += cp
        else:
            assignable.append(
                {
                    "kind": "catalog",
                    "obj": pm,
                    "code": pm.module.code,
                    "cp": int(pm.module.credit_points or 0),
                    "offered_in": pm.module.offered_in,
                    "admin_semester": pm.semester,
                    "late_bias": False,
                }
            )

    for sbm in StudentBucketModule.objects.filter(student=profile).select_related(
        "module"
    ):
        if sbm.module.code in planned_codes:
            continue
        status = (sbm.status or "").lower()
        sem = max(1, min(sbm.semester, target_semesters))
        if sem != sbm.semester:
            sbm.semester = sem
            sbm.save(update_fields=["semester"])
        if status != "planned":
            cp = int(sbm.module.credit_points or 0)
            locked_cp_by_semester[sem] += cp
            locked_total_cp += cp
            continue
        assignable.append(
            {
                "kind": "bucket",
                "obj": sbm,
                "code": sbm.module.code,
                "cp": int(sbm.module.credit_points or 0),
                "offered_in": sbm.module.offered_in,
                "admin_semester": None,
                "late_bias": True,
            }
        )

    for pm in PlannedModule.objects.filter(
        student=profile, custom_module__isnull=False
    ).select_related("custom_module"):
        cm = pm.custom_module
        status = (pm.status or "").lower()
        sem = max(1, min(pm.semester, target_semesters))
        if sem != pm.semester:
            pm.semester = sem
            pm.save(update_fields=["semester"])
        if status != "planned":
            cp = int(cm.credit_points or 0)
            locked_cp_by_semester[sem] += cp
            locked_total_cp += cp
            continue
        assignable.append(
            {
                "kind": "custom",
                "obj": pm,
                "code": cm.code,
                "cp": int(cm.credit_points or 0),
                "offered_in": cm.offered_in,
                "admin_semester": pm.semester if avg_cp > 0 else None,
                "late_bias": False,
            }
        )

    assignable_total_cp = sum(item["cp"] for item in assignable)
    total_cp = locked_total_cp + assignable_total_cp
    if total_cp <= 0:
        return

    target_cp = avg_cp if avg_cp > 0 else (total_cp / target_semesters)

    totals_by_semester = {
        sem: locked_cp_by_semester.get(sem, 0) for sem in range(1, target_semesters + 1)
    }

    def _restrictiveness(offered_in: Optional[str]) -> int:
        offered = (offered_in or "WS/SS").strip().upper()
        return 0 if offered in {"WS", "SS"} else 1

    def _semester_cost(
        sem: int,
        cp: int,
        admin_semester: Optional[int],
        late_bias: bool,
    ) -> float:
        total = totals_by_semester.get(sem, 0) + cp
        overload = max(0.0, total - target_cp)
        under = max(0.0, target_cp - total)
        cost = (overload * overload) + (under * 0.1)
        if admin_semester is not None:
            cost += abs(sem - admin_semester) * 0.5
        if late_bias:
            cost += (target_semesters - sem) * 0.25
        return cost

    assignable.sort(
        key=lambda item: (
            1 if item["kind"] == "bucket" else 0,
            _restrictiveness(item["offered_in"]),
            -item["cp"],
            item["code"],
        )
    )

    assigned: List[Dict[str, Any]] = []
    for item in assignable:
        valid = _valid_semesters_for_item(item["offered_in"], item["admin_semester"])
        if not valid:
            valid = list(range(1, target_semesters + 1))
        sem = min(
            valid,
            key=lambda s: (
                _semester_cost(
                    s,
                    item["cp"],
                    item["admin_semester"],
                    item.get("late_bias", False),
                ),
                s,
            ),
        )
        totals_by_semester[sem] = totals_by_semester.get(sem, 0) + item["cp"]
        item["semester"] = sem
        item["valid_semesters"] = valid
        assigned.append(item)

        obj = item["obj"]
        obj.semester = sem
        obj.save(update_fields=["semester"])

    # Second pass: balance overloaded semesters while respecting admin windows.
    def _find_move():
        overloaded = sorted(
            totals_by_semester.items(),
            key=lambda kv: kv[1],
            reverse=True,
        )
        underloaded = sorted(
            totals_by_semester.items(),
            key=lambda kv: kv[1],
        )
        if not overloaded or not underloaded:
            return None
        high_sem, high_cp = overloaded[0]
        low_sem, low_cp = underloaded[0]
        if high_cp <= target_cp or low_cp >= target_cp:
            return None

        candidates = [
            item
            for item in assigned
            if item["semester"] == high_sem and low_sem in item["valid_semesters"]
        ]
        filtered = [
            item
            for item in candidates
            if item["kind"] != "bucket" or low_sem >= high_sem
        ]
        if filtered:
            candidates = filtered
        candidates.sort(
            key=lambda item: (
                0 if item["kind"] != "catalog" else 1,
                -item["cp"],
                item["code"],
            )
        )
        for item in candidates:
            new_high = high_cp - item["cp"]
            new_low = low_cp + item["cp"]
            if new_high >= target_cp or new_low <= target_cp:
                return item, high_sem, low_sem
        return None

    for _ in range(len(assigned) * 2):
        move = _find_move()
        if not move:
            break
        item, high_sem, low_sem = move
        totals_by_semester[high_sem] -= item["cp"]
        totals_by_semester[low_sem] += item["cp"]
        item["semester"] = low_sem
        obj = item["obj"]
        obj.semester = low_sem
        obj.save(update_fields=["semester"])


def reset_plan_to_default(profile: StudentProfile) -> None:
    if not profile.po_version_id:
        return

    target_semesters = profile.target_semesters or 6
    if target_semesters <= 0:
        return

    start = (profile.starting_semester or "").strip().upper()
    start_is_winter = start.endswith("W") or start.endswith("WS")

    def _default_semester_for_module(module: Module) -> int:
        module_type = (module.type or "").upper()
        if module_type == "THESIS":
            valid = _valid_semesters_for_offered_in(
                module.offered_in,
                target_semesters=target_semesters,
                start_is_winter=start_is_winter,
            )
            return max(valid) if valid else target_semesters

        bucket_info = get_module_bucket(module.code)
        if bucket_info and profile.po_version_id:
            pb = PoBucket.objects.filter(
                po_version=profile.po_version,
                bucket__key=bucket_info.get("key"),
            ).first()
            if pb:
                sem = module.bucket_placements.filter(bucket_id=pb.bucket_id).values_list(
                    "ws_semester" if start_is_winter else "ss_semester",
                    flat=True,
                ).first()
                if sem:
                    return max(1, min(int(sem), target_semesters))

        # Fallback: keep current semester within target range
        return 1

    for pm in PlannedModule.objects.filter(student=profile, module__isnull=False).select_related("module"):
        default_sem = _default_semester_for_module(pm.module)
        if pm.semester != default_sem:
            pm.semester = default_sem
            pm.save(update_fields=["semester"])

    # Reassign StudentBucketModule and custom modules using equal split across target semesters.
    assignable = []
    for sbm in StudentBucketModule.objects.filter(student=profile).select_related("module"):
        assignable.append(
            {
                "kind": "bucket",
                "obj": sbm,
                "code": sbm.module.code,
                "cp": int(sbm.module.credit_points or 0),
                "offered_in": sbm.module.offered_in,
            }
        )

    for pm in PlannedModule.objects.filter(
        student=profile, custom_module__isnull=False
    ).select_related("custom_module"):
        cm = pm.custom_module
        assignable.append(
            {
                "kind": "custom",
                "obj": pm,
                "code": cm.code,
                "cp": int(cm.credit_points or 0),
                "offered_in": cm.offered_in,
            }
        )

    total_cp = sum(item["cp"] for item in assignable)
    if not assignable or total_cp <= 0:
        return

    target_cp = total_cp / target_semesters
    totals_by_semester = {sem: 0 for sem in range(1, target_semesters + 1)}

    def _pick_semester(candidates: List[int], cp: int) -> int:
        if not candidates:
            return 1
        with_capacity = [
            sem
            for sem in candidates
            if totals_by_semester.get(sem, 0) + cp <= target_cp
        ]
        pool = with_capacity or candidates
        return min(pool, key=lambda sem: (totals_by_semester.get(sem, 0), sem))

    assignable.sort(key=lambda item: (-item["cp"], item["code"]))
    for item in assignable:
        valid = _valid_semesters_for_offered_in(
            item["offered_in"],
            target_semesters=target_semesters,
            start_is_winter=start_is_winter,
        )
        sem = _pick_semester(valid, item["cp"])
        totals_by_semester[sem] = totals_by_semester.get(sem, 0) + item["cp"]
        obj = item["obj"]
        if obj.semester != sem:
            obj.semester = sem
            obj.save(update_fields=["semester"])


def _build_student_plan_response(profile: StudentProfile) -> StudentPlanResponse:
    """
    Build the UI payload in one go (dedup maps + items), so Next.js can render
    without additional per-module calls.
    """
    # Import locally to avoid circular import between models and api.schemas
    from apps.student.api.schemas import (
        BucketData,
        CatalogModuleData,
        CustomModuleData,
        ExamAttemptItem,
        ModuleRef,
        PlanItem,
        StudentPlanPayload,
        StudentPlanProfileSnapshot,
        StudentPlanResponse,
    )

    # Profile snapshot
    po_code = profile.po_version.code if profile.po_version_id else ""
    specialization_code = (
        profile.specialization.key if profile.specialization_id else None
    )
    program_code = profile.program.code if profile.program_id else ""
    onboarding_status = profile.onboarding_status
    onboarding_progress = profile.onboarding_progress

    required_total_cp = None
    ruleset = None
    if profile.po_version_id:
        ruleset = _get_active_ruleset(po_version=profile.po_version)
        if ruleset:
            required_total_cp = ruleset.required_total_credit_points

    # Earned credits from passed exams (distinct by module/custom module)
    earned_cp = profile.earned_credit_points
    if earned_cp is None and profile.id:
        earned_cp = 0
        seen_refs = set()
        for attempt in (
            ExamAttempt.objects.filter(student=profile, status="passed")
            .select_related("module", "custom_module")
        ):
            if attempt.module_id:
                key = ("catalog", attempt.module_id)
                if key in seen_refs:
                    continue
                seen_refs.add(key)
                earned_cp += attempt.module.credit_points or 0
            elif attempt.custom_module_id:
                key = ("custom", attempt.custom_module_id)
                if key in seen_refs:
                    continue
                seen_refs.add(key)
                earned_cp += attempt.custom_module.credit_points or 0

    # Planned modules (items)
    planned_qs = (
        PlannedModule.objects.filter(student=profile)
        .select_related("module", "custom_module")
        .order_by("semester", "created_at")
    )
    

    items: List[PlanItem] = []
    catalog_codes: List[str] = []
    custom_codes: List[str] = []

    for pm in planned_qs:
        if pm.module_id:
            ref = ModuleRef(kind="catalog", code=pm.module.code)
            catalog_codes.append(pm.module.code)
        else:
            # Custom modules must have code (recommended)
            ref = ModuleRef(kind="custom", code=pm.custom_module.code)
            custom_codes.append(pm.custom_module.code)

        items.append(
            PlanItem(
                ref=ref,
                semester=pm.semester,
                status=pm.status,
                note=pm.notes or "",
            )
        )

    # Include specialization selections (StudentBucketModule) if not already planned
    sbm_qs = (
        StudentBucketModule.objects.filter(student=profile)
        .select_related("module", "po_bucket")
    )
    for sbm in sbm_qs:
        code = sbm.module.code
        if code in catalog_codes:
            continue
        catalog_codes.append(code)
        items.append(
            PlanItem(
                ref=ModuleRef(kind="catalog", code=code),
                semester=sbm.semester,
                status=sbm.status,
                note=sbm.notes or "",
            )
        )

    # Dedup codes (preserve order)
    def _dedupe(seq: List[str]) -> List[str]:
        seen = set()
        out: List[str] = []
        for x in seq:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out

    catalog_codes = _dedupe(catalog_codes)
    custom_codes = _dedupe(custom_codes)

    # Exam attempts (guide-only; no grade)
    attempts_qs = (
        ExamAttempt.objects.filter(student=profile)
        .select_related("module", "custom_module")
        .order_by("created_at")
    )

    attempts_by_code: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"written": 0, "oral": 0, "other": 0}
    )
    exam_attempts: List[ExamAttemptItem] = []
    for a in attempts_qs:
        if a.module_id:
            mod_ref = ModuleRef(kind="catalog", code=a.module.code)
            code = a.module.code
        else:
            mod_ref = ModuleRef(kind="custom", code=a.custom_module.code)
            code = a.custom_module.code

        exam_attempts.append(
            ExamAttemptItem(
                module_ref=mod_ref,
                kind=a.kind,
                status=a.status,
                exam_period=a.exam_period,
                attempt_no=a.attempt_no,
            )
        )

        status = (a.status or "").lower()
        if status not in ("passed", "failed", "missed_deadline", "no_show"):
            continue
        kind = (a.kind or "").lower()
        if kind == "written":
            attempts_by_code[code]["written"] += 1
        elif kind == "oral":
            attempts_by_code[code]["oral"] += 1
        else:
            attempts_by_code[code]["other"] += 1

    bucket_ancestors: Dict[str, Set[str]] = {}
    max_attempts_rules: List[Any] = []
    if ruleset:
        max_attempts_rules = list(
            ruleset.exam_rules.filter(is_active=True, kind=ExamRuleKind.MAX_ATTEMPTS)
            .select_related("bucket", "bucket__bucket", "specialization")
        )
    if profile.po_version_id and max_attempts_rules:
        bucket_ancestors = _bucket_ancestors_by_key(profile.po_version)

    spec_keys_by_code: Dict[str, Set[str]] = defaultdict(set)
    if catalog_codes and max_attempts_rules:
        for code, spec_key in (
            SpecModule.objects.filter(module__code__in=catalog_codes)
            .select_related("specialization", "module")
            .values_list("module__code", "specialization__key")
        ):
            if spec_key:
                spec_keys_by_code[code].add(spec_key)

    # Catalog expansion map (only modules used in plan)
    catalog: Dict[str, CatalogModuleData] = {}
    if catalog_codes:
        # Prefer student's explicit bucket selection (StudentBucketModule) when present.
        sbm_bucket_by_code = {}
        sbm_parent_by_code = {}
        sbm_qs = (
            StudentBucketModule.objects.filter(student=profile)
            .select_related("po_bucket", "po_bucket__bucket", "po_bucket__parent", "po_bucket__parent__bucket", "module")
        )
        for sbm in sbm_qs:
            code = sbm.module.code
            bucket_key = sbm.po_bucket.bucket.key if sbm.po_bucket_id else None
            parent_key = (
                sbm.po_bucket.parent.bucket.key
                if sbm.po_bucket_id and sbm.po_bucket.parent_id
                else None
            )
            sbm_bucket_by_code[code] = bucket_key
            sbm_parent_by_code[code] = parent_key

        for m in Module.objects.filter(code__in=catalog_codes):
            bucket_key = sbm_bucket_by_code.get(m.code)
            parent_bucket_key = sbm_parent_by_code.get(m.code)

            if not bucket_key:
                bucket_info = get_module_bucket(m.code)
                bucket_key = bucket_info["key"] if bucket_info else None
                parent_bucket_info = (
                    get_parent_bucket(
                        po_version_code=profile.po_version.code, bucket_key=bucket_key
                    )
                    if bucket_key and profile.po_version_id
                    else None
                )
                parent_bucket_key = (
                    parent_bucket_info["key"] if parent_bucket_info else None
                )

            rule = _pick_max_attempts_rule(
                bucket_key=bucket_key,
                specialization_keys=spec_keys_by_code.get(m.code, set()),
                rules=max_attempts_rules,
                bucket_ancestors=bucket_ancestors,
            )
            counts = attempts_by_code.get(m.code, {})
            attempts = _count_attempts_for_rule(
                rule=rule,
                counts=counts,
                exams_mode=m.exams_mode,
            )
            max_attempts = _rule_max_attempts(rule) if rule else None

            catalog[m.code] = CatalogModuleData(
                code=m.code,
                name_de=getattr(m, "name_de", None),
                name_en=getattr(m, "name_en", None),
                credit_points=m.credit_points,
                area=m.area,
                offered_in=m.offered_in,
                url=m.url,
                bucket=bucket_key,
                parent_bucket=parent_bucket_key,
                attempts=attempts,
                max_attempts=max_attempts,
            )

    # Custom expansion map (only custom modules used in plan)
    custom: Dict[str, CustomModuleData] = {}
    if custom_codes:
        for cm in CustomModule.objects.filter(student=profile, code__in=custom_codes):
            rule = _pick_max_attempts_rule(
                bucket_key=cm.bucket_hint or None,
                specialization_keys=set(),
                rules=max_attempts_rules,
                bucket_ancestors=bucket_ancestors,
            )
            counts = attempts_by_code.get(cm.code, {})
            attempts = _count_attempts_for_rule(
                rule=rule,
                counts=counts,
                exams_mode=None,
            )
            max_attempts = _rule_max_attempts(rule) if rule else None

            custom[cm.code] = CustomModuleData(
                code=cm.code,
                title=cm.title,
                credit_points=cm.credit_points,
                bucket_hint=cm.bucket_hint or "",
                module_type=cm.module_type or None,
                offered_in=cm.offered_in,
                attempts=attempts,
                max_attempts=max_attempts,
            )

    # Buckets expansion map (MVP: all buckets for the student's program if PO is set)
    buckets: Dict[str, BucketData] = {}
    if profile.po_version_id:
        bqs = (
            PoBucket.objects.filter(po_version=profile.po_version)
            .select_related("bucket")
            .order_by("bucket__key")
        )
        for pb in bqs:
            b = pb.bucket
            buckets[b.key] = BucketData(
                key=b.key,
                name_de=getattr(b, "name_de", None),
                name_en=getattr(b, "name_en", None),
                bucket_type=pb.bucket_type,
            )

    payload = StudentPlanPayload(
        items=items,
        catalog=catalog,
        custom=custom,
        buckets=buckets,
        exam_attempts=exam_attempts,
    )

    return StudentPlanResponse(
        profile=StudentPlanProfileSnapshot(
            po_code=po_code,
            name=profile.user.username or None,
            first_name=profile.user.first_name or "",
            last_name=profile.user.last_name or "",
            email=profile.user.email or "",
            specialization_code=specialization_code,
            starting_semester=profile.starting_semester or "",
            current_semester=profile.current_semester or 1,
            target_semesters=profile.target_semesters or 6,
            avg_cp_per_semester=profile.avg_cp_per_semester,
            earned_credit_points=earned_cp,
            required_total_credit_points=required_total_cp,
            program_code=program_code,
            onboarding_status=onboarding_status,
            onboarding_progress=onboarding_progress,
            matriculation_number=profile.matriculation_number or "",
        ),
        plan=payload,
    )
