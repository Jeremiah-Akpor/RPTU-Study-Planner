from __future__ import annotations

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

# Unfold-compatible fallback

from unfold.admin import ModelAdmin as BaseModelAdmin
from unfold.admin import StackedInline
from apps.student.models import RoleAccess


from .models import (
    StudentProfile,
    PlannedModule,
    CustomModule,
    ExamAttempt,
    StudentBucketModule,
)


# -----------------------------
# Inlines
# -----------------------------


class PlannedModuleInline(StackedInline):
    model = PlannedModule
    extra = 0
    fields = ("module", "custom_module", "semester", "status", "notes")
    autocomplete_fields = ("module", "custom_module")
    ordering = ("semester",)
    show_change_link = True

    collapsible = True


class CustomModuleInline(StackedInline):
    model = CustomModule
    extra = 0
    fields = ("code", "title", "credit_points", "bucket_hint", "notes")
    show_change_link = True

    collapsible = True


class ExamAttemptInline(StackedInline):
    model = ExamAttempt
    extra = 0
    fields = ("module", "custom_module", "exam_period", "kind", "status", "attempt_no")
    autocomplete_fields = ("module", "custom_module")
    show_change_link = True
    collapsible = True


class StudentBucketModuleInline(StackedInline):
    model = StudentBucketModule
    extra = 0
    fields = ("po_bucket", "module", "semester", "status", "notes")
    autocomplete_fields = ("module",)
    show_change_link = True

    collapsible = True


# -----------------------------
# Admins
# -----------------------------


@admin.register(StudentProfile)
class StudentProfileAdmin(BaseModelAdmin):
    list_display = (
        "user",
        "matriculation_number",
        "po_version",
        "specialization",
        "starting_semester",
        "earned_credit_points",
        "updated_at",
    )
    list_filter = ("po_version", "specialization")
    search_fields = (
        "user__username",
        "user__email",
        "user__first_name",
        "user__last_name",
        "matriculation_number",
        "po_version__code",
    )
    autocomplete_fields = ("user", "po_version", "specialization")
    ordering = ("-updated_at",)

    fieldsets = (
        (_("Identity"), {"fields": ("user", "matriculation_number")}),
        (
            _("Study Setup"),
            {
                "fields": (
                    "program",
                    "po_version",
                    "specialization",
                    "starting_semester",
                    "current_semester",
                    "target_semesters",
                    "earned_credit_points",
                    
                    
                )
            },
        ),
        (_("Onboarding"), {"fields": ("onboarding_status", "onboarding_progress")}),
        (_("Terms of Service"), {"fields": ("terms_accepted_at", "terms_version")}),
        (_("Timestamps"), {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")

    inlines = (
        PlannedModuleInline,
        CustomModuleInline,
        ExamAttemptInline,
        StudentBucketModuleInline,
    )


@admin.register(PlannedModule)
class PlannedModuleAdmin(BaseModelAdmin):
    list_display = (
        "student",
        "display_ref",
        "semester",
        "status",
        "updated_at",
    )
    list_filter = ("status", "semester")
    search_fields = (
        "student__user__username",
        "student__user__email",
        "module__code",
        "custom_module__code",
        "custom_module__title",
    )
    autocomplete_fields = ("student", "module", "custom_module")
    ordering = ("student", "semester", "-updated_at")

    fields = (
        "student",
        "module",
        "custom_module",
        "semester",
        "status",
        "notes",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description=_("Module"))
    def display_ref(self, obj: PlannedModule) -> str:
        if obj.module_id:
            return obj.module.code
        if obj.custom_module_id:
            return f"custom:{obj.custom_module.code}"
        return "-"


@admin.register(CustomModule)
class CustomModuleAdmin(BaseModelAdmin):
    list_display = (
        "student",
        "code",
        "title",
        "credit_points",
        "bucket_hint",
        "updated_at",
    )
    list_filter = ("bucket_hint",)
    search_fields = (
        "student__user__username",
        "student__user__email",
        "code",
        "title",
    )
    autocomplete_fields = ("student",)
    ordering = ("student", "code")

    fields = (
        "student",
        "code",
        "title",
        "credit_points",
        "bucket_hint",
        "notes",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("created_at", "updated_at")


@admin.register(ExamAttempt)
class ExamAttemptAdmin(BaseModelAdmin):
    list_display = (
        "student",
        "display_ref",
        "exam_period",
        "kind",
        "status",
        "attempt_no",
        "updated_at",
    )
    list_filter = ("status", "kind", "exam_period")
    search_fields = (
        "student__user__username",
        "student__user__email",
        "module__code",
        "custom_module__code",
        "custom_module__title",
        "exam_period",
    )
    autocomplete_fields = ("student", "module", "custom_module")
    ordering = ("student", "-updated_at")

    fields = (
        "student",
        "module",
        "custom_module",
        "exam_period",
        "kind",
        "status",
        "attempt_no",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description=_("Module"))
    def display_ref(self, obj: ExamAttempt) -> str:
        if obj.module_id:
            return obj.module.code
        if obj.custom_module_id:
            return f"custom:{obj.custom_module.code}"
        return "-"


@admin.register(StudentBucketModule)
class StudentBucketModuleAdmin(BaseModelAdmin):
    list_display = (
        "student",
        "po_bucket",
        "module",
        "status",
        "semester",
        "notes",
        "updated_at",
    )
    list_filter = ("po_bucket",)
    search_fields = (
        "student__user__username",
        "student__user__email",
        "po_bucket__name",
        "module__code",
    )
    autocomplete_fields = ("student", "po_bucket", "module")
    ordering = ("student", "po_bucket", "module")

    fields = (
        "student",
        "po_bucket",
        "module",
        "status",
        "semester",
        "notes",
        "created_at",
        "updated_at",
    )
    readonly_fields = ("created_at", "updated_at")


# -----------------------------
# RoleAccess Admin
# -----------------------------
@admin.register(RoleAccess)
class RoleAccessAdmin(BaseModelAdmin):
    list_display = ("user", "role", "status", "reviewed_by", "updated_at")
    list_filter = ("role", "status")
    search_fields = ("user__email", "user__username")
    autocomplete_fields = ("user", "reviewed_by")
