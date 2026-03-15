from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.catalog.models import Module

from .profile import StudentProfile
from .custom_module import CustomModule


class PlannedModule(TimeStampedModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        PASSED = "passed", _("Passed")
        FAILED = "failed", _("Failed")

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="planned_modules",
    )

    # Exactly one of these two should be set:
    module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="planned_instances",
    )

    custom_module = models.ForeignKey(
        CustomModule,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="planned_instances",
    )

    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PLANNED,
    )

    semester = models.PositiveSmallIntegerField(
        help_text=_("Target semester number (1..N) in the student's plan."),
    )

    notes = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["student", "semester"]),
            models.Index(fields=["student", "status"]),
        ]
        constraints = [
            # prevent duplicate placements of same catalog module per student
            models.UniqueConstraint(
                fields=["student", "module"],
                name="uniq_student_catalog_module",
                condition=models.Q(module__isnull=False),
            ),
            # prevent duplicate placements of same custom module per student
            models.UniqueConstraint(
                fields=["student", "custom_module"],
                name="uniq_student_custom_module",
                condition=models.Q(custom_module__isnull=False),
            ),
        ]

    def clean(self):
        if self.semester < 1:
            raise ValidationError(_("Semester must be >= 1."))

        has_catalog = self.module_id is not None
        has_custom = self.custom_module_id is not None

        if has_catalog and has_custom:
            raise ValidationError(_("Choose either a catalog module OR a custom module, not both."))

        if not has_catalog and not has_custom:
            raise ValidationError(_("You must select a catalog module or a custom module."))

        # Safety: ensure the custom module belongs to the same student
        if has_custom and self.student_id and self.custom_module.student_id != self.student_id:
            raise ValidationError(_("Custom module does not belong to this student."))

    def save(self, *args, **kwargs):
        # Cap semester to student's target if provided.
        if self.student_id and self.student.target_semesters:
            if self.semester > self.student.target_semesters:
                self.semester = self.student.target_semesters
        self.full_clean()
        return super().save(*args, **kwargs)

    # -------- derived helpers used by validation / API --------

    @property
    def effective_code(self) -> str:
        if self.module_id:
            return self.module.code
        # custom code may be empty; return empty string rather than None
        return self.custom_module.code or ""

    @property
    def effective_title(self) -> str:
        if self.module_id:
            return self.module.name_en  # UI can choose de/en later
        return self.custom_module.title

    @property
    def effective_credit_points(self) -> int:
        if self.module_id:
            return self.module.credit_points
        return int(self.custom_module.credit_points)

    @property
    def effective_bucket_hint(self) -> str:
        if self.module_id:
            return ""  # for catalog modules, bucket comes from rules/crosswalk anyway
        return self.custom_module.bucket_hint or ""

    def __str__(self):
        return f"{self.student_id}:{self.effective_code} ({self.status})"


class StudentBucketModule(TimeStampedModel):
    """
    Student-specific selection: "for this student, treat this module as belonging
    to this PoBucket for rule evaluation".
    """
    student = models.ForeignKey(
        "student.StudentProfile",
        on_delete=models.CASCADE,
        related_name="bucket_module_selections",
    )
    po_bucket = models.ForeignKey(
        "catalog.PoBucket",
        on_delete=models.PROTECT,
        related_name="student_selections",
    )
    module = models.ForeignKey(
        "catalog.Module",
        on_delete=models.PROTECT,
        related_name="+",
    )
    status = models.CharField(
        max_length=16,
        choices=PlannedModule.Status.choices,
        default=PlannedModule.Status.PLANNED,
    )
    semester = models.PositiveSmallIntegerField(
        help_text=_("Target semester number (1..N) in the student's plan."),
        default=1,
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "po_bucket", "module"],
                name="uniq_student_bucket_module",
            ),
        ]

    def save(self, *args, **kwargs):
        # Cap semester to student's target if provided.
        if self.student_id and self.student.target_semesters:
            if self.semester > self.student.target_semesters:
                self.semester = self.student.target_semesters
        self.full_clean()
        return super().save(*args, **kwargs)
