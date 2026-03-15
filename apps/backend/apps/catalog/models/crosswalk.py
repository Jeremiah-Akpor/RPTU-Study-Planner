from django.db import models
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _
from apps.catalog.models import Module


class Crosswalk(TimeStampedModel):
    """
    Represents a relationship between two modules, often used to indicate
    that one module can be substituted for another.
    """

    from_module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        related_name="crosswalk_from",
        verbose_name=_("From module"),
        help_text=_("The source module (can be substituted)."),
    )
    to_module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        related_name="crosswalk_to",
        verbose_name=_("To module"),
        help_text=_("The destination module (substitute)."),
    )
    reason = models.TextField(
        verbose_name=_("Reason"),
        help_text=_("Explanation for the substitution or relationship."),
    )
    rule_ref = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name=_("Rule reference"),
        help_text=_("Optional reference to a rule/regulation defining this crosswalk."),
    )
    po_version = models.ForeignKey(
        "catalog.POVersion",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="crosswalk_entries",
        verbose_name=_("PO Version"),
        help_text=_("If set, this substitution rule applies only to this PO version."),
    )


    class Meta:
        unique_together = ("from_module", "to_module")
        verbose_name = _("Crosswalk Entry")
        verbose_name_plural = _("Crosswalk Entries")
        constraints = [
            models.CheckConstraint(
                name="crosswalk_no_self",
                condition=~models.Q(from_module=models.F("to_module")),
            ),
             # Global uniqueness for global rules (po_version is NULL)
            models.UniqueConstraint(
                fields=["from_module", "to_module"],
                condition=models.Q(po_version__isnull=True),
                name="uniq_crosswalk_global_pair",
            ),
            # PO-specific uniqueness
            models.UniqueConstraint(
                fields=["po_version", "from_module", "to_module"],
                name="uniq_crosswalk_po_pair",
            ),
        ]