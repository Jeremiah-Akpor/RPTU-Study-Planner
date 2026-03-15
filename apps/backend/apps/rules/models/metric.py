from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from .ruleset import PoRuleSet


class Aggregation(models.TextChoices):
    """
    Supported aggregation functions for a Metric.
    """

    SUM = "sum", _("sum")
    COUNT = "count", _("count")
    AVG = "avg", _("avg")
    MAX = "max", _("max")
    MIN = "min", _("min")
    EXISTS = "exists", _("exists")


class MetricType(models.TextChoices):
    """
    How a Metric defines its domain of modules:

    - BUCKET_LP_SUM: pre-defined bucket (PoBucket), sum of LPs in that bucket.
    - SELECTOR: free-form selector defined by a JSON filter expression.
    """

    BUCKET_LP_SUM = "bucket_lp_sum", _("Bucket LP Sum")
    SELECTOR = "selector", _("Custom Selector")


class Metric(TimeStampedModel):
    """
    A single numeric metric attached to a PoRuleSet.

    Conceptually, a Metric describes:
      domain     = "planned_modules"
      filters    = subset of modules (bucket-based or custom selector)
      aggregation, value_field, distinct, round_to

    There are two ways to specify the filter:
    - metric_type = BUCKET_LP_SUM:
        use a catalog.PoBucket linked to the same POVersion.
    - metric_type = SELECTOR:
        use a JSON 'filters' structure in selector_params,
        authored via the custom selector UI.

    The compiled form of the metric (what the evaluator reads) is stored
    in selector_jsonb so that evaluation does not depend on UI details.
    """

    ruleset = models.ForeignKey(
        "PoRuleSet",
        on_delete=models.CASCADE,
        related_name="metrics",
        help_text=_("The PO rule set this metric belongs to."),
        verbose_name=_("Rule Set"),
    )

    code = models.CharField(
        max_length=64,
        db_index=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9._-]+$",
                _("Use lowercase letters, digits, dot, underscore, or dash."),
            )
        ],
        help_text=_("Short code (e.g. 'sum.core.total'). Unique within a ruleset."),
        verbose_name=_("Code")
    )
    title = models.CharField(
        max_length=256,
        blank=True,
        help_text=_("Human-readable label shown in UIs and reports."),
        verbose_name=_("Title")
    )
    description = models.TextField(
        blank=True,
        help_text=_("Optional longer description or notes for this metric."),
        verbose_name=_("Description")
    )

    metric_type = models.CharField(
        max_length=32,
        choices=MetricType.choices,
        default=MetricType.SELECTOR,
        help_text=_("How the metric’s filter domain is defined."),
        verbose_name=_("Metric Type")
    )

    # For the BUCKET_LP_SUM type and optional selector scoping
    bucket = models.ForeignKey(
        "catalog.PoBucket",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text=_(
            "Bucket used by this metric. "
            "Required for 'Bucket LP Sum'. "
            "Optional for 'Custom Selector' to scope the selector to a specific bucket. "
            "Must belong to the same PO version as the ruleset."
        ),
        verbose_name=_("Bucket"),
    )

    # For the SELECTOR authoring: filter definition as JSON
    selector_params = models.JSONField(
        default=dict,
        blank=True,
        help_text=_(
            "For metric_type = 'Custom Selector': JSON structure with "
            "{'domain': 'planned_modules', 'filters': [...]}."
        ),
        verbose_name=_("Selector Parameters"),
    )

    # Canonical compiled selector (what the evaluator reads)
    selector_jsonb = models.JSONField(
        default=dict,
        blank=True,
        help_text=_(
            "Compiled, normalized selector used at evaluation time. "
            "Derived from metric_type, selector_params, aggregation, etc."
        ),
        verbose_name=_("Selector JSONB"),
    )

    # Normalized knobs (used for preview/override and compilation)
    aggregation = models.CharField(
        max_length=16,
        choices=Aggregation.choices,
        default=Aggregation.SUM,
        help_text=_("Aggregation function over the filtered modules."),
        verbose_name=_("Aggregation")
    )
    value_field = models.CharField(
        max_length=64,
        default="credit_points",
        help_text=_(
            "Field to aggregate (e.g. 'credit_points', 'grade'). "
            "For EXISTS and COUNT this is usually forced to '1'."
        ),
        verbose_name=_("Value Field")
    )
    distinct = models.BooleanField(
        default=False,
        choices=[(True, _("Yes")), (False, _("No"))],
        help_text=_("Whether to aggregate over distinct values."),
        verbose_name=_("Distinct"),
    )
    round_to = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text=_(
            "Optional rounding precision (e.g. 0 = integer, 1 = one decimal). "
            "If null, no explicit rounding is applied."
        ),
        
        verbose_name=_("Round To"),
    )

    class Meta:
        ordering = ["code"]
        constraints = [
            # Each ruleset cannot have two metrics with the same code
            models.UniqueConstraint(
                fields=["ruleset", "code"],
                name="uniq_metric_code_per_ruleset",
            ),
        ]
        indexes = [
            models.Index(fields=["ruleset", "code"], name="metric_ruleset_code_idx"),
            models.Index(fields=["ruleset"], name="metric_ruleset_idx"),
        ]

    def __str__(self) -> str:
        """
        Return a compact human-readable representation, used in admin lists.
        """
        pv_code = getattr(getattr(self.ruleset, "po_version", None), "code", "?")
        return f"{pv_code}:{self.code} [{self.aggregation}({self.value_field})]"

    # ---- validation & compilation ------------------------------------------

    def clean(self):
        """
        Model-level validation that enforces consistency between:

        - metric_type and bucket / selector_params
        - aggregation and value_field

        This is called by full_clean() inside save(), and also by forms
        (e.g., ModelForm.is_valid()).
        """
        errors = {}

        if self.metric_type == MetricType.BUCKET_LP_SUM:
            # Bucket is mandatory
            if not self.bucket_id:
                errors["bucket"] = _("Bucket is required for 'Bucket LP Sum'.")
            else:
                # Ensure bucket belongs to the same POVersion as the ruleset
                if getattr(self.bucket, "po_version_id", None) != self.ruleset.po_version_id:
                    errors["bucket"] = _(
                        "Bucket must belong to the same PO version as this ruleset."
                    )

            # Semantics: always sum credit_points for bucket-based metrics
            self.aggregation = Aggregation.SUM
            self.value_field = "credit_points"

        elif self.metric_type == MetricType.SELECTOR:
            # Bucket is OPTIONAL for selector metrics, but if provided it must match ruleset PO version
            if self.bucket_id:
                if getattr(self.bucket, "po_version_id", None) != self.ruleset.po_version_id:
                    errors["bucket"] = _(
                        "Bucket must belong to the same PO version as this ruleset."
                    )

            # Ensure we have at least one filter
            filters = (self.selector_params or {}).get("filters", [])
            if not isinstance(filters, list) or len(filters) == 0:
                errors["selector_params"] = _(
                    "Provide at least one filter for a Custom Selector."
                )

            # EXISTS semantics: only check for existence, so value is constant 1
            if self.aggregation == Aggregation.EXISTS:
                self.value_field = "1"

        if errors:
            raise ValidationError(errors)


    def compile_metric(self) -> dict:
        """
        Build the canonical selector JSON structure used by the evaluator.

        This merges:
        - metric_type (bucket-based vs selector-based)
        - selector_params["filters"] (for custom selectors)
        - aggregation / value_field / distinct / round_to

        Returns
        -------
        dict
            A normalized structure like:
            {
                "domain": "planned_modules",
                "filters": [...],
                "aggregation": "sum",
                "value_field": "credit_points",
                "distinct": false,
                "round_to": null,
            }
        """
        payload: dict = {
            "domain": "planned_modules",
            "filters": [],
            "aggregation": self.aggregation or Aggregation.SUM,
            "value_field": self.value_field or "credit_points",
            "distinct": bool(self.distinct),
            "round_to": self.round_to,
        }

        if self.metric_type == MetricType.BUCKET_LP_SUM:
            # Filter is simply "bucket_id = <bucket>"
            payload["filters"].append(
                {"field": "bucket_id", "op": "=", "value": self.bucket_id}
            )
            payload["aggregation"] = Aggregation.SUM
            payload["value_field"] = "credit_points"

        elif self.metric_type == MetricType.SELECTOR:
            src = self.selector_params or {}
            if src.get("filters"):
                payload["filters"].extend(src["filters"])

            # Prefer explicit aggregation/value_field; fall back to selector_params
            payload["aggregation"] = self.aggregation or src.get(
                "aggregation", Aggregation.SUM
            )
            payload["value_field"] = self.value_field or src.get(
                "value_field", "credit_points"
            )

        return payload

    def save(self, *args, **kwargs):
        """
        Validate, compile, and persist the metric.

        - full_clean() enforces model-level constraints (see clean()).
        - selector_jsonb is updated from the current state via compile_metric().
        """
        self.full_clean()
        self.selector_jsonb = self.compile_metric()
        super().save(*args, **kwargs)


__all__ = ["Aggregation", "MetricType", "Metric"]
