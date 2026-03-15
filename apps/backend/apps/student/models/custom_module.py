from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.catalog.models.module import ModuleType

from .profile import StudentProfile


class CustomModule(TimeStampedModel):
    """
    Student-defined module used for Ergänzung / ÜQ etc.
    Student-scoped: two students can define similar custom modules independently.
    """

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="custom_modules",
    )

    code = models.CharField(
        max_length=64,
        help_text=_("Optional custom code (e.g., 'LANG-DE-B2')."),
    )

    title = models.CharField(
        max_length=255,
        help_text=_("Custom module title."),
    )

    credit_points = models.PositiveSmallIntegerField(
        help_text=_("Credit points (LP)."),
    )

    module_type = models.CharField(
        max_length=16,
        choices=ModuleType.choices,
        default=ModuleType.SONSTIGES,
        help_text=_("Module type (e.g., lecture, project)."),
    )
    offered_in = models.CharField(
        max_length=5,
        choices=[("WS", _("Winter semester")), ("SS", _("Summer semester")), ("WS/SS", _("Winter/Summer semester"))],
        default="WS/SS",
        verbose_name=_("Offered in"),
        help_text=_("The semester(s) in which the module is offered."),
    )

    # Optional hint used by your rules/normalizer to classify (e.g. 'UEQ' or a bucket key)
    bucket_hint = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text=_("Optional bucket hint (e.g., 'UEQ' or a bucket key)."),
    )

    notes = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["student"]),
            models.Index(fields=["student", "bucket_hint"]),
        ]
        constraints = [
            # If code is provided, keep it unique per student (common UX expectation)
            models.UniqueConstraint(
                fields=["student", "code"],
                name="uniq_custommodule_student_code",
                condition=models.Q(code__gt=""),
            )
        ]

    def clean(self):
        if not (self.title or "").strip():
            raise ValidationError(_("Custom module title is required."))

        if self.credit_points <= 0:
            raise ValidationError(_("Credit points must be > 0."))

        if self.module_type not in {c[0] for c in ModuleType.choices}:
            raise ValidationError(_("Invalid module type."))
        if self.offered_in not in {"WS", "SS", "WS/SS"}:
            raise ValidationError(_("Invalid offered-in semester."))

    def __str__(self):
        return f"CustomModule(student={self.student_id}, title={self.title}, lp={self.credit_points})"
