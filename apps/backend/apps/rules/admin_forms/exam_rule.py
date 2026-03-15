import json

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _



from .exam_params import validate_exam_params
from apps.catalog.models import PoBucket, POSpecializationOption
from apps.rules.models import ExamRule, ExamRuleKind
from .exam_params import normalize_exam_params, validate_exam_params

from unfold.widgets import (
    UnfoldAdminSelectWidget,
    UnfoldAdminTextInputWidget,
    UnfoldBooleanSwitchWidget,
    UnfoldAdminIntegerFieldWidget,
)
from unfold.contrib.forms.widgets import WysiwygWidget

REPLACEABLE_TYPES = ["VERT", "ERG"]  

class ExamRuleInlineForm(forms.ModelForm):
    """
    Inline form for ExamRule inside the PoRuleSet wizard.

    Design goals (mirrors ConstraintInlineForm):
    - params_jsonb is opaque storage (hidden)
    - JS provides a friendly editor (user never types JSON)
    - validation is skipped when DELETE is set
    - bucket + specialization scoped by PO version
    - UI uses single-select (by design), model remains M2M
    """
    

    class Media:
        # JS renders the friendly parameter editor and writes JSON back
        js = ("customfiles/js/examrule_inline.js",)
        

    class Meta:
        model = ExamRule
        fields = [
            "key",
            "title",
            "severity",
            "kind",
            "bucket",
            "specialization",
            "replacement_from_bucket",
            "replacement_to_bucket",
            "params_jsonb",
            "message_template_de",
            "message_template_en",
            "is_active",
            "sort_order",
        ]
        widgets = {
            "key": UnfoldAdminTextInputWidget(),
            "title": UnfoldAdminTextInputWidget(),
            "severity": UnfoldAdminSelectWidget(),
            "kind": UnfoldAdminSelectWidget(),

            # SINGLE-select on purpose (UI constraint)
            "bucket": UnfoldAdminSelectWidget(),
            "specialization": UnfoldAdminSelectWidget(),
            "replacement_from_bucket": UnfoldAdminSelectWidget(),
            "replacement_to_bucket": UnfoldAdminSelectWidget(),

            # Hidden: JS is the only writer
            "params_jsonb": forms.HiddenInput(),

            "message_template_de": WysiwygWidget(),
            "message_template_en": WysiwygWidget(),
            "is_active": UnfoldBooleanSwitchWidget(),
            "sort_order": UnfoldAdminIntegerFieldWidget(),
        }

    def __init__(self, *args, **kwargs):
        self.po_version = kwargs.pop("po_version", None)
        super().__init__(*args, **kwargs)
        

        # --- Scope selectable objects by PO version ---
        if self.po_version:
            if "bucket" in self.fields:
                self.fields["bucket"].queryset = (
                    PoBucket.objects.select_related("bucket")
                    .filter(po_version=self.po_version)
                    .order_by("bucket__key")
                )
                self.fields["bucket"].help_text = _(
                    "Optional filter. If set, applies to this bucket and all child buckets."
                )
                self.fields["bucket"].required = False
                self.fields["bucket"].empty_label = _("— No bucket filter (global) —")
                
            if "specialization" in self.fields:
                self.fields["specialization"].queryset = (
                    POSpecializationOption.objects.select_related("specialization")
                    .filter(po_version=self.po_version)
                    .order_by("specialization__key")
                )
                self.fields["specialization"].help_text = _(
                    "Optional filter. If set, applies only to modules in this specialization."
                )
                self.fields["specialization"].required = False
                self.fields["specialization"].empty_label = _("— No specialization filter —")
            
            

            if "replacement_from_bucket" in self.fields:
                self.fields["replacement_from_bucket"].queryset = (
                    PoBucket.objects.select_related("bucket")
                    .filter(po_version=self.po_version, bucket_type__in=REPLACEABLE_TYPES)
                    .order_by("bucket__key")
                )
                self.fields["replacement_from_bucket"].required = False
                self.fields["replacement_from_bucket"].empty_label = _("— Select source bucket —")

            if "replacement_to_bucket" in self.fields:
                self.fields["replacement_to_bucket"].queryset = (
                    PoBucket.objects.select_related("bucket")
                    .filter(po_version=self.po_version, bucket_type__in=REPLACEABLE_TYPES)
                    .order_by("bucket__key")
                )
                self.fields["replacement_to_bucket"].required = False
                self.fields["replacement_to_bucket"].empty_label = _("— Select target bucket —")
    # JSON hydration for JS editor
    # ------------------------------------------------------------------
    @property
    def params_initial_json(self) -> str:
        """
        JSON string used by the JS editor for initial hydration.
        Always returns a valid JSON object string.
        """
        val = self.initial.get("params_jsonb")

        if val is None and self.instance and self.instance.pk:
            val = self.instance.params_jsonb

        if not isinstance(val, dict):
            val = {}

        return json.dumps(val)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def clean(self):
        cleaned = super().clean()

        # deleted rows bypass all validation
        if cleaned.get("DELETE"):
            return cleaned

        # --- Key contract ---
        key = (cleaned.get("key") or "").strip()
        if key and not key.startswith("exam."):
            self.add_error("key", _("Key must start with 'exam.'"))
        cleaned["key"] = key

        # --- Params contract ---
        params = cleaned.get("params_jsonb")
        if params in (None, ""):
            params = {}

        if not isinstance(params, dict):
            self.add_error("params_jsonb", _("Exam rule parameters must be a JSON object."))
            # Stop here; other validations assume dict
            raise ValidationError(_("Invalid exam rule parameters."))

        kind = cleaned.get("kind")

        # Validate normalized dict (NOT cleaned["params_jsonb"] which may be raw)
        errors = validate_exam_params(kind, params)

        if errors:
            # Constraint-style: attach useful messages
            for e in errors:
                # e.field is usually "max_attempts" / "within_periods_first_retake" etc.
                self.add_error("params_jsonb", f"{e.field}: {e.message}")

            raise ValidationError(_("Invalid exam rule parameters."))
        
        # replacement-only requirements
        if cleaned.get("kind") == ExamRuleKind.REPLACEMENT:
            if not cleaned.get("replacement_from_bucket"):
                raise ValidationError({"replacement_from_bucket": _("Required for Replacement rules.")})
            if cleaned.get("replacement_from_bucket"):
                from_bucket_type = cleaned.get("replacement_from_bucket").bucket_type
                if from_bucket_type not in REPLACEABLE_TYPES:
                    raise ValidationError({"replacement_from_bucket": _("Source bucket must be of type VERT or ERG.")})
                
            if not cleaned.get("replacement_to_bucket"):
                raise ValidationError({"replacement_to_bucket": _("Required for Replacement rules.")})
            if cleaned.get("replacement_to_bucket"):
                to_bucket_type = cleaned.get("replacement_to_bucket").bucket_type
                if to_bucket_type not in REPLACEABLE_TYPES:
                    raise ValidationError({"replacement_to_bucket": _("Target bucket must be of type VERT or ERG.")})
            
        else:
            cleaned["replacement_from_bucket"] = None
            cleaned["replacement_to_bucket"] = None

        cleaned["params_jsonb"] = params

        # If we already added any errors above, fail
        if self.errors:
            raise ValidationError(_("Invalid exam rule."))

        return cleaned

    
    


__all__ = ["ExamRuleInlineForm"]
