from django.db import models
from django.core.exceptions import ValidationError
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _


class DenyList(TimeStampedModel):
    denied_module = models.ForeignKey(
        "catalog.Module",
        on_delete=models.PROTECT,
        related_name="denylist_entries",
        verbose_name=_("Denied module"),
        help_text=_("The module that is not allowed for the program or PO version."),
    )
    # REQUIRED now
    program = models.ForeignKey(
        "catalog.Program",
        on_delete=models.CASCADE,
        related_name="denylist_entries",
        verbose_name=_("Program"),
        help_text=_("The study program for which the module is denied."),
    )
    # Optional — if set, must belong to `program`
    po_version = models.ForeignKey(
        "catalog.POVersion",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="denylist_entries",
        verbose_name=_("PO Version"),
        help_text=_("Optional: the specific PO version (must belong to the program)."),
    )
    reason = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("Reason"),
        help_text=_("Optional explanation for why the module is denied."),
    )

    class Meta:
        constraints = [
            # (1) Program-wide unique (no PO)
            models.UniqueConstraint(
                fields=["denied_module", "program"],
                condition=models.Q(po_version__isnull=True),
                name="uniq_deny_program_only",
            ),
            # (2) PO-specific unique (PO implies program, enforced below)
            models.UniqueConstraint(
                fields=["denied_module", "po_version"],
                name="uniq_deny_po_only",
            ),
        ]
        indexes = [
            models.Index(fields=["denied_module"]),
            models.Index(fields=["program"]),
            models.Index(fields=["po_version"]),
        ]
        verbose_name = _("Denylist Entry")
        verbose_name_plural = _("Denylist Entries")

    def clean(self):
        # If PO is set, it must belong to program
        if self.po_version_id and self.po_version.program_id != self.program_id:
            raise ValidationError(_("po_version must belong to the given program."))

    def save(self, *args, **kwargs):
        # If PO is set, auto-sync program for safety (prevents admin/API mismatch)
        if self.po_version_id:
            self.program_id = self.po_version.program_id
        self.full_clean()
        return super().save(*args, **kwargs)
