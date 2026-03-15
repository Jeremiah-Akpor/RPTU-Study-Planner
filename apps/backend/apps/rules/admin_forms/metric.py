
import json
import logging

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import get_language, gettext_lazy as _

from unfold.widgets import (
    UnfoldAdminSelectWidget,
    UnfoldAdminTextInputWidget,
    UnfoldAdminIntegerFieldWidget,
    UnfoldBooleanSwitchWidget,
)
from unfold.contrib.forms.widgets import WysiwygWidget

from apps.rules.models import Metric, MetricType, Aggregation
from .metric_selector import make_selector_formset, rows_to_filters
from apps.catalog.models import PoBucket

logger = logging.getLogger(__name__)


class MetricInlineForm(forms.ModelForm):
    """
    Inline form for a Metric inside the PoRuleSet wizard.

    Responsibilities
    ----------------
    - Normal metric fields: code, title, description, metric_type, bucket,
      aggregation, value_field, distinct, round_to.
    - Selector authoring:
        - On GET: exposes `selector_initial_json` which is used by the
          metric_inline.js file to hydrate the custom selector UI with
          existing filters.
        - On POST: parses nested selector-row inputs and writes a normalized
          filter list into `selector_params`, so that the `Metric` model
          can compile `selector_jsonb` in its `save()` method.
    """

    class Media:
        # Attach the custom JS that renders and manages selector rows.
        js = ("customfiles/js/metric_inline.js",)

    class Meta:
        model = Metric
        fields = [
            "code",
            "title",
            "description",
            "metric_type",
            "bucket",
            "selector_params",
            "aggregation",
            "value_field",
            "distinct",
            "round_to",
        ]
        widgets = {
            "code": UnfoldAdminTextInputWidget(),
            "title": UnfoldAdminTextInputWidget(),
            "description": WysiwygWidget(),
            "metric_type": UnfoldAdminSelectWidget(),
            "bucket": UnfoldAdminSelectWidget(),
            "selector_params": UnfoldAdminSelectWidget(),
            "aggregation": UnfoldAdminSelectWidget(),
            "value_field": UnfoldAdminTextInputWidget(),
            "distinct": UnfoldBooleanSwitchWidget(),
            "round_to": UnfoldAdminIntegerFieldWidget(),
        }

    def __init__(self, *args, **kwargs):
        """
        - Restrict the Bucket choices to the current PO version (if provided).
        - Compute a JSON representation of the current selector filters
          (`selector_initial_json`) so the JS can hydrate the selector UI
          on page load for existing metrics.
        """
        

        self.po_version = kwargs.pop("po_version", None)
        super().__init__(*args, **kwargs)

        # Filter bucket choices by PO version, if we know it.
        if self.po_version:
            self.fields["bucket"].queryset = (
                PoBucket.objects.select_related("bucket")
                .filter(po_version=self.po_version)
                .order_by("bucket__key")
            )
        self.fields["bucket"].required = False

        # Prepare JSON for initial selector rows (for JS hydration on GET).
        instance = self.instance
        src_filters = []

        # Prefer compiled selector_jsonb as canonical.
        if (
            instance
            and getattr(instance, "selector_jsonb", None)
            and instance.selector_jsonb.get("filters")
        ):
            src_filters = instance.selector_jsonb.get("filters") or []
        # Fallback to selector_params if needed.
        elif (
            instance
            and getattr(instance, "selector_params", None)
            and (instance.selector_params or {}).get("filters")
        ):
            src_filters = (instance.selector_params or {}).get("filters") or []

        # Send raw filter objects to JS: {field, op, value}.
        self.selector_initial_json = json.dumps(src_filters)

    def has_changed(self):
        """
        Extend default change detection to include nested selector rows.

        A Metric form is considered 'changed' if:
        - Any normal model field changed (the default behaviour), OR
        - Any nested selector-row input for this metric is present in POST
          (keys starting with `<prefix>-selector-`).
        """
        base_changed = super().has_changed()
        if base_changed:
            return True

        if self.data:
            nested_prefix = f"{self.prefix}-selector-"
            for key in self.data.keys():
                if key.startswith(nested_prefix):
                    # There is selector data for this metric in POST.
                    return True

        return False

    def clean(self):
        """
        Enforce Metric-specific rules and populate `selector_params`
        for SELECTOR metrics.

        Behaviour
        ---------
        - If the metric is marked for deletion (DELETE), we skip custom logic.
        - For BUCKET_LP_SUM:
            * Force `selector_params` to `{}`.
            * Force aggregation to SUM and value_field to "credit_points".
        - For SELECTOR:
            * Build a nested selector formset (CustomSelectorRowForm) from POST.
            * Validate all selector rows.
            * Convert them to a normalized filter list and store under
              `selector_params["filters"]`.
            * Apply guardrails for aggregation/value_field:
                  - EXISTS → value_field = "1"
                  - COUNT and empty value_field → value_field = "1"
        """
        cleaned = super().clean()

        # If the parent metric is being deleted, skip further validation.
        if cleaned.get("DELETE"):
            return cleaned

        metric_type = cleaned.get("metric_type")
        language_code = get_language() or "en"
        prefix = self.prefix  # e.g. "metrics-0"
        nested_prefix = f"{prefix}-selector"  # e.g. "metrics-0-selector"

        logger.debug("MIF.clean[%s] metric_type=%s", prefix, metric_type)

        # --- BUCKET_LP_SUM: force selector_params empty & fixed agg/value_field ---
        if metric_type == MetricType.BUCKET_LP_SUM:
            cleaned["selector_params"] = {}
            cleaned["aggregation"] = Aggregation.SUM
            cleaned["value_field"] = "credit_points"
            return cleaned

        # --- SELECTOR: always parse from POSTed rows ---
        if metric_type == MetricType.SELECTOR:
            logger.debug(
                "MIF.clean[%s] building selector formset prefix=%s",
                prefix,
                nested_prefix,
            )

            # We do NOT pass `initial` here - POST is the canonical source.
            sel_fs = make_selector_formset(
                prefix=nested_prefix,
                language_code=language_code,
                data=self.data,  # full POST; formset filters by prefix
                initial=None,
            )

            if not sel_fs.is_valid():
                logger.debug(
                    "MIF.clean[%s] sel_fs invalid, errors=%s",
                    prefix,
                    sel_fs.errors,
                )
                # Bubble nested errors into this metric form.
                self.add_error(None, _("Invalid custom selector rows."))
                for eform in sel_fs.forms:
                    for field, errs in eform.errors.items():
                        for err in errs:
                            self.add_error(None, f"{field}: {err}")
                raise ValidationError(_("Invalid custom selector rows."))

            filters = rows_to_filters(sel_fs)
            logger.debug(
                "MIF.clean[%s] extracted %d filters from nested formset",
                prefix,
                len(filters),
            )

            if not filters:
                # No usable filters from POST at all → hard error.
                raise ValidationError(
                    {
                        "selector_params": _(
                            "Provide at least one filter for a Custom Selector."
                        )
                    }
                )

            cleaned["selector_params"] = {
                "domain": "planned_modules",
                "filters": filters,
            }

            # Guardrails based on aggregation/value_field.
            agg = cleaned.get("aggregation") or Aggregation.SUM
            if agg == Aggregation.EXISTS:
                cleaned["value_field"] = "1"
            elif agg == Aggregation.COUNT and not cleaned.get("value_field"):
                cleaned["value_field"] = "1"

        return cleaned
