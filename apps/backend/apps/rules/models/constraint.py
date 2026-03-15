from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from .ruleset import PoRuleSet


class ConstraintSeverity(models.TextChoices):
    """
    Severity level of a Constraint violation.

    - error: hard violation, blocks the plan
    - warning: soft violation, shown but can be ignored
    - info: purely informational
    """

    ERROR = "error", _("Error")
    WARNING = "warning", _("Warning")
    INFO = "info", _("Info")


class Constraint(TimeStampedModel):
    """
    A single logical constraint attached to a PoRuleSet.

    Conceptually, a Constraint describes:

      - a JSONLogic expression over the evaluation context
      - a severity (error / warning / info)
      - a message template for user-facing feedback
      - optional internal notes

    The expression is stored in `expr_jsonb` as a normalized JSONLogic tree.
    """

    ruleset = models.ForeignKey(
        "PoRuleSet",
        on_delete=models.CASCADE,
        related_name="constraints",
        help_text=_("The PO rule set this constraint belongs to."),
        verbose_name=_("Rule Set")
    )

    key = models.CharField(
        max_length=64,
        db_index=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9._-]+$",
                _("Use lowercase letters, digits, dot, underscore, or dash."),
            )
        ],
        help_text=_("Short key (e.g. 'min.core.lp'). Unique within a ruleset."),
        verbose_name=_("Key")
    )

    severity = models.CharField(
        max_length=16,
        choices=ConstraintSeverity.choices,
        default=ConstraintSeverity.ERROR,
        help_text=_("How severe a violation of this constraint is."),
        verbose_name=_("Severity")
    )

    expr_jsonb = models.JSONField(
        default=dict,
        blank=True,
        help_text=_(
            "JSONLogic expression describing when this constraint is violated. "
            "Must be a valid JSON object."
        ),
        verbose_name=_("Expression")
    )

    message_template_de = models.TextField(
        help_text=_(
            "User-facing message shown when the constraint is violated. "
        ),
        verbose_name=_("Message Template (German)"),
        default=" Constraint verletzt."
    )
    
    message_template_en = models.TextField(
        help_text=_(
            "User-facing message shown when the constraint is violated. "
        ),
        verbose_name=_("Message Template (English)"),
        default=" Constraint violated."
    )

    notes = models.TextField(
        blank=True,
        help_text=_("Internal notes or explanation for this constraint."),
        verbose_name=_("Notes")
    )

    class Meta:
        ordering = ["key"]
        constraints = [
            models.UniqueConstraint(
                fields=["ruleset", "key"],
                name="uniq_constraint_key_per_ruleset",
            ),
        ]
        indexes = [
            models.Index(
                fields=["ruleset", "key"], name="constraint_ruleset_key_idx"
            ),
            models.Index(
                fields=["ruleset"], name="constraint_ruleset_idx"
            ),
        ]

    def __str__(self) -> str:
        pv_code = getattr(getattr(self.ruleset, "po_version", None), "code", "?")
        return f"{pv_code}:{self.key} [{self.severity}]"

    def clean(self):
        """
        Basic validation that `expr_jsonb` is a JSON object (dict).

        
        """
        errors = {}
        if self.expr_jsonb is None:
            self.expr_jsonb = {}

        if not isinstance(self.expr_jsonb, dict):
            errors["expr_jsonb"] = _(
                "Expression must be a JSON object (JSONLogic tree)."
            )

        if errors:
            raise ValidationError(errors)



__all__ = ["ConstraintSeverity", "Constraint"]
