from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.catalog.models import Module

from .profile import StudentProfile
from .custom_module import CustomModule


class ExamAttempt(TimeStampedModel):
    class Kind(models.TextChoices):
        WRITTEN = "WRITTEN", _("Written")
        ORAL = "ORAL", _("Oral")
        OTHER = "OTHER", _("Other")

    class Status(models.TextChoices):
        PASSED = "passed", _("Passed")
        FAILED = "failed", _("Failed")
        # WITHDRAWN = "withdrawn", _("Withdrawn")  # optional
        # NO_SHOW = "no_show", _("No show")        # optional

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="exam_attempts",
    )

    # Attempt is for either a catalog module or a custom module (same pattern as PlannedModule)
    module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="exam_attempts",
    )

    custom_module = models.ForeignKey(
        CustomModule,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="exam_attempts",
    )

    exam_period = models.CharField(
        max_length=16,
        help_text=_("Exam period code like '2022W', '2023S'."),
    )
    
    attempt_no = models.PositiveSmallIntegerField(
        default=1,
        help_text=_("Attempt number (1..n)."),
    )

    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.WRITTEN)
    status = models.CharField(max_length=16, choices=Status.choices)

    class Meta:
        indexes = [
            models.Index(fields=["student", "exam_period"]),
            models.Index(fields=["student", "status"]),
        ]

    def clean(self):
        has_catalog = self.module_id is not None
        has_custom = self.custom_module_id is not None

        if has_catalog and has_custom:
            raise ValidationError(
                _("Choose either a catalog module OR a custom module, not both.")
            )

        if not has_catalog and not has_custom:
            raise ValidationError(
                _("You must select a catalog module or a custom module.")
            )

        if not (self.exam_period or "").strip():
            raise ValidationError(_("Exam period is required."))

        if has_custom and self.custom_module.student_id != self.student_id:
            raise ValidationError(_("Custom module does not belong to this student."))

    @property
    def module_code(self) -> str:
        if self.module_id:
            return self.module.code
        return (
            self.custom_module.code or ""
        )  
