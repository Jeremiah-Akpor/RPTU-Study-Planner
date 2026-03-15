from django.db import models
from django.core.validators import MinValueValidator
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _


class POVersion(TimeStampedModel):
    """
    Represents a specific version of a program's examination regulations (Prüfungsordnung).
    A program can have multiple PO versions over time.
    """

    program = models.ForeignKey(
        "Program",
        on_delete=models.CASCADE,
        related_name="po_versions",
        verbose_name=_("Program"),
        help_text=_("The academic program this PO version belongs to."),
    )
    code = models.SlugField(
        max_length=64,
        editable=False,
        db_index=True,
        verbose_name=_("Code"),
        help_text=_("A unique, human-readable code for the version within the program (e.g., 'po2018')."),
    )
    year = models.PositiveIntegerField(
        default=2018,
        validators=[MinValueValidator(1900)],
        verbose_name=_("Year"),
        help_text=_("Year of the PO version, e.g., 2018."),
    )
    effective_from = models.DateField(
        verbose_name=_("Effective from"),
        help_text=_("Date from which this version is effective."),
    )
    effective_to = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Effective to"),
        help_text=_("Date until which this version is effective."),
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("active", _("active")),
            ("deprecated", _("deprecated")),
            ("draft", _("draft")),
        ],
        default="active",
        verbose_name=_("Status"),
        help_text=_("The current status of this PO version."),
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes"),
        help_text=_("Additional notes or details about the version."),
    )

    def __str__(self):
        return f"{self.code}"

    def _compute_code(self) -> str:
        return f"{self.program.code}-PO-{self.year}"

    def clean(self):

        expected = self._compute_code()
        self.code = expected

    def save(self, *args, **kwargs):
        # ensure code is correct for *all* creation/updates
        self.code = self._compute_code()
        self.full_clean()
        return super().save(*args, **kwargs)

    class Meta:
        ordering = ["-effective_from"]
        verbose_name = "PO Version"
        verbose_name_plural = "PO Versions"
        unique_together = ("program", "code")
        constraints = [
            models.CheckConstraint(
                name="poversion_dates_chk",
                condition=models.Q(effective_to__isnull=True)
                | models.Q(effective_from__lte=models.F("effective_to")),
            ),
            models.UniqueConstraint(
                fields=["program"],
                condition=models.Q(status="active"),
                name="poversion_one_active_per_program",
            ),
            models.UniqueConstraint(
                fields=["program", "year"], name="poversion_one_per_year_per_program"
            ),
        ]
