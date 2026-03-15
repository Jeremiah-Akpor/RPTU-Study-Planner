# apps/rules/admin_forms/constraint.py
import json

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from unfold.widgets import UnfoldAdminSelectWidget, UnfoldAdminTextInputWidget
from unfold.contrib.forms.widgets import WysiwygWidget

from apps.rules.models import Constraint
from .constraint_expr import make_constraint_expr_formset, expr_rows_to_jsonlogic, jsonlogic_to_expr_rows


class ConstraintInlineForm(forms.ModelForm):
    """
    Inline form for a Constraint inside the PoRuleSet wizard.

    """

    class Media:
        # Attach the custom JS that manages constraint cards
        # (expand/collapse, delete, badge syncing).
        js = ("customfiles/js/constraint_inline.js",)

    class Meta:
        model = Constraint
        fields = [
            "key",
            "severity",
            "expr_jsonb",
            "message_template_de",
            "message_template_en",
            "notes",
        ]
        widgets = {
            "key": UnfoldAdminTextInputWidget(),
            "severity": UnfoldAdminSelectWidget(),
            # For expr_jsonb you might later replace this with a nicer JSON editor.
            "expr_jsonb": UnfoldAdminTextInputWidget(
                attrs={"data-constraint-expr": "1"}
            ),
            "message_template_de": WysiwygWidget(),
            "message_template_en": WysiwygWidget(),
        
            "notes": WysiwygWidget(),
        }


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        instance = self.instance
        src = {}
        if instance and getattr(instance, "expr_jsonb", None):
            src = instance.expr_jsonb or {}
            
        # --- combiner hydration ("and" default, detect "or" wrapper) ---
        # UI reads this via: data-combine="{{ form.expr_combine_initial }}"
        combine = "and"
        if isinstance(src, dict) and "or" in src and isinstance(src.get("or"), list):
            combine = "or"
        self.expr_combine_initial = combine

        # hydrate rows for JS
        rows = jsonlogic_to_expr_rows(src)
        self.expr_initial_json = json.dumps(rows)

    def has_changed(self):
        base = super().has_changed()
        if base:
            return True

        if self.data:
            nested_prefix = f"{self.prefix}-expr-"
            for key in self.data.keys():
                if key.startswith(nested_prefix):
                    return True
        return False

    def clean(self):
        cleaned = super().clean()
        

        if cleaned.get("DELETE"):
            return cleaned

        prefix = self.prefix                    # e.g. constraints-0
        nested_prefix = f"{prefix}-expr"        # e.g. constraints-0-expr

        fs = make_constraint_expr_formset(
            prefix=nested_prefix,
            data=self.data,
            initial=None,
        )

        if not fs.is_valid():
            self.add_error(None, _("Invalid constraint rules."))
            for f in fs.forms:
                for field, errs in f.errors.items():
                    for err in errs:
                        self.add_error(None, f"{field}: {err}")
            raise ValidationError(_("Invalid constraint rules."))

        # --- read combiner (posted by <select name="{{ form.prefix }}-expr-combine">) ---
        combine_key = f"{prefix}-expr-combine"
        combine = (self.data.get(combine_key) or "and").strip().lower()
        if combine not in ("and", "or"):
            combine = "and"

        #  pass combine into compiler
        expr = expr_rows_to_jsonlogic(fs, combine=combine)

        if not expr:
            raise ValidationError({"expr_jsonb": _("Provide at least one rule.")})

        cleaned["expr_jsonb"] = expr
        return cleaned
