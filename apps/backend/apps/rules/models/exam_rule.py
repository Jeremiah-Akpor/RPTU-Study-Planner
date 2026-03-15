from django.utils.translation import gettext_lazy as _
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from apps.catalog.models import PoBucket, Specialization
from apps.core.models import TimeStampedModel


class ExamRuleKind(models.TextChoices):

    MAX_ATTEMPTS = "MAX_ATTEMPTS", _("Max attempts")
    RETAKE_DEADLINE = "RETAKE_DEADLINE", _("Retake deadline")
    # MISSED_DEADLINE = "MISSED_DEADLINE", _("Missed deadline counts as fail")
    # ORAL_SUPPLEMENTARY = "ORAL_SUPPLEMENTARY", _("Oral supplementary exam")
    REPLACEMENT = "REPLACEMENT", _("Replacement rules")


class ExamSeverity(models.TextChoices):
    """
    Severity level of a Constraint violation.

    - error: hard violation, blocks the plan
    - warning: soft violation, shown but can be ignored
    - info: purely informational
    """

    ERROR = "error", _("Error")
    WARNING = "warning", _("Warning")


class ExamRule(TimeStampedModel):

    ruleset = models.ForeignKey(
        "rules.PoRuleSet",
        on_delete=models.CASCADE,
        related_name="exam_rules",
        help_text=_("The PO rule set this exam rule is attached to."),
        verbose_name=_("Rule Set"),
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
        help_text=_("Short key (e.g. 'exam.max_attempts'). Unique within a ruleset."),
    )
    title = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text=_("Optional human-friendly label shown in UIs."),
        verbose_name=_("Title"),
    )
    severity = models.CharField(
        max_length=20,
        choices=ExamSeverity.choices,
        default=ExamSeverity.ERROR,
        help_text=_("How severe a violation of this exam rule is."),
        verbose_name=_("Severity"),
    )
    kind = models.CharField(
        max_length=40,
        choices=ExamRuleKind.choices,
        default=ExamRuleKind.MAX_ATTEMPTS,
        help_text=_("Category of exam rule that controls evaluation semantics."),
        verbose_name=_("Kind"),
    )

    # Scope (optional): apply rule only if module is in any of these.
    bucket = models.ForeignKey(
        PoBucket,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="exam_rules",
        verbose_name=_("Bucket"),
    )

    specialization = models.ForeignKey(
        Specialization,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="exam_rules",
        verbose_name=_("Specialization"), 
    )
    
    replacement_from_bucket = models.ForeignKey(
        PoBucket,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="exam_rules_replacement_from",
        verbose_name=_("Replace from bucket"),
    )

    replacement_to_bucket = models.ForeignKey(
        PoBucket,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="exam_rules_replacement_to",
        verbose_name=_("Replace to bucket"),
    )

    params_jsonb = models.JSONField(
        default=dict,
        blank=True,
        help_text=_("Parameters needed to evaluate this exam rule (JSON object)."),
    )
    message_template_de = models.TextField(
        blank=True,
        default="",
        help_text=_("User-facing message template (German) when this rule is violated."),
        verbose_name=_("Message Template (German)"),
    )
    message_template_en = models.TextField(
        blank=True,
        default="",
        help_text=_("User-facing message template (English) when this rule is violated."),
        verbose_name=_("Message Template (English)"),
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Toggle to include or ignore this rule during evaluation."),
        verbose_name=_("Is Active"),
    )
    sort_order = models.PositiveIntegerField(
        default=0,
        help_text=_("Optional ordering hint for displaying rules."),
        verbose_name=_("Sort Order"),
    )

    class Meta:
        unique_together = [("ruleset", "key")]
        indexes = [
            models.Index(fields=["ruleset", "kind", "is_active"]),
            models.Index(fields=["ruleset", "sort_order"]),
        ]

    def clean(self):
        if self.key and not self.key.startswith("exam."):
            raise ValidationError({"key": "Exam rule keys must start with 'exam.'"})
        if self.params_jsonb is not None and not isinstance(self.params_jsonb, dict):
            raise ValidationError(
                {"params_jsonb": "params_jsonb must be a JSON object."}
            )
    
    def __str__(self):
        return f"{self.key} ({self.kind})"


__all__ = ["ExamRule", "ExamRuleKind"]
