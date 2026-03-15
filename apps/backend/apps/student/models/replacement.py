from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.catalog.models import Module, PoBucket, POVersion
from apps.rules.models import ExamRule

from .profile import StudentProfile


class ModuleReplacement(TimeStampedModel):
    """
    History of module replacements applied by a student.
    """

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="module_replacements",
    )
    po_version = models.ForeignKey(
        POVersion,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="module_replacements",
    )
    rule = models.ForeignKey(
        ExamRule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="module_replacements",
    )

    from_module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        related_name="replacements_from",
    )
    to_module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        related_name="replacements_to",
    )
    from_bucket = models.ForeignKey(
        PoBucket,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replacements_from",
    )
    to_bucket = models.ForeignKey(
        PoBucket,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replacements_to",
    )

    transfer_exam_state = models.BooleanField(
        default=True,
        help_text=_("Whether exam attempts/state should be transferred to the new module."),
    )
    irreversible = models.BooleanField(
        default=False,
        help_text=_("If true, this replacement should not be reversed."),
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Marks the currently active replacement for the student."),
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["student", "is_active"]),
            models.Index(fields=["student", "from_module"]),
            models.Index(fields=["student", "to_module"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "from_module"],
                condition=Q(is_active=True),
                name="uniq_active_replacement_per_module",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_id}: {self.from_module_id} -> {self.to_module_id}"


__all__ = ["ModuleReplacement"]
