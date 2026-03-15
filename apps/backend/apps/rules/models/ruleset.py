from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class RuleStatus(models.TextChoices):
    """
    Status of a PoRuleSet, i.e. whether the rules are currently in use.

    Only one PoRuleSet per PO version may be ACTIVE at a time
    (enforced via a partial unique constraint on PoRuleSet).
    """

    ACTIVE = "active", _("active")
    DEPRECATED = "deprecated", _("deprecated")
    DRAFT = "draft", _("draft")


class PoRuleSet(TimeStampedModel):
    """
    A concrete set of rules for one Prüfungsordnung (PO) version.

    Examples:
    - "BSC-INF-PO-2018 rules draft (2025-11-14 → 2026-12-18)"
    - "BSC-INF-PO-2023 rules active (2024-10-01 → ∞)"

    A PoRuleSet groups multiple Metric objects and has:
    - a life-cycle status (draft / active / deprecated)
    - an optional validity window (effective_from / effective_to)
    """

    po_version = models.ForeignKey(
        "catalog.POVersion",
        on_delete=models.CASCADE,
        verbose_name=_("PO Version"),
        help_text=_("The PO version this rule set belongs to."),
    )
    status = models.CharField(
        max_length=12,
        choices=RuleStatus.choices,
        default=RuleStatus.DRAFT,
        verbose_name=_("Status"),
        help_text=_("Lifecycle status of this PO rule set."),
    )
    effective_from = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Effective from"),
        help_text=_("Date from which this rule set applies (optional)."),
    )
    effective_to = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Effective to"),
        help_text=_("Last date on which this rule set is valid (optional)."),
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_("Notes"),
        help_text=_("Additional notes for this rule set."),
    )
    required_total_credit_points = models.PositiveSmallIntegerField(
        default=180,
        verbose_name=_("Required total credit points"),
        help_text=_("Total credit points required to complete the program."),
    )

    class Meta:
        constraints = [
            # At most one ACTIVE ruleset per PO version
            models.UniqueConstraint(
                fields=["po_version", "status"],
                condition=models.Q(status="active"),
                name="uniq_active_ruleset_per_po",
            ),
            # If an end date is set, it must not be before the start date
            models.CheckConstraint(
                condition=(
                    models.Q(effective_to__isnull=True)
                    | models.Q(effective_to__gte=models.F("effective_from"))
                ),
                name="check_effective_dates",
            ),
        ]
        ordering = ["-effective_from", "-created_at"]
        verbose_name = _("PO Rule Set")
        verbose_name_plural = _("PO Rule Sets")
        indexes = [
            models.Index(fields=["po_version"], name="ruleset_po_status_idx"),
        ]

    def __str__(self) -> str:
        return (
            f"{self.po_version.code} rules status: {self.status} "
            f"({self.effective_from} => {self.effective_to or '∞'})"
        )


__all__ = ["RuleStatus", "PoRuleSet"]
