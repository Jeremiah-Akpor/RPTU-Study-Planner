
from django import forms
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.contrib.admin.options import HORIZONTAL

from crispy_forms.helper import FormHelper
from unfold.layout import Submit
from unfold.widgets import (
    UnfoldAdminSelectWidget,
    UnfoldAdminRadioSelectWidget,
    UnfoldAdminDateWidget,
    UnfoldAdminIntegerFieldWidget
)
from unfold.contrib.forms.widgets import WysiwygWidget

from apps.rules.models import PoRuleSet


class PoRuleSetFormHelper(FormHelper):
    """
    Crispy-Forms helper for the PoRuleSet form.

    - Disables automatic `<form>` tag rendering (Unfold already wraps it).
    - Uses the Unfold crispy template pack.
    - Adds generic submit buttons (not actually used as real actions, but
      required by the template / crispy integration).
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.template_pack = "unfold_crispy"
        self.form_tag = False
        self.form_id = "po-ruleset-form"
        self.template = "unfold_crispy/layout/table_inline_formset.html"
        self.add_input(Submit("submit", _("Another submit")))
        self.add_input(Submit("submit", _("Submit")))


class PoRuleSetForm(forms.ModelForm):
    """
    Parent form for PoRuleSet in the Rules Studio wizard.

    Notes
    -----
    - The `po_version` field has HTMX attributes so that selecting a PO version
      triggers the initial metric formset to be loaded into `#metrics-container`.
    - All widgets use Unfold admin components for styling.
    """

    class Meta:
        model = PoRuleSet
        fields = [
            "po_version",
            "status",
            "effective_from",
            "effective_to",
            "required_total_credit_points",
            "notes",
        ]
        widgets = {
            "po_version": UnfoldAdminSelectWidget(
                attrs={
                    "hx-post": reverse_lazy("create-metrics"),
                    "hx-target": "#metrics-container",
                    "hx-trigger": "change",
                    "hx-swap": "innerHTML",
                    "hx-include": "#id_po_version",
                    "id": "id_po_version",
                }
            ),
            "status": UnfoldAdminRadioSelectWidget(
                radio_style=HORIZONTAL,
            ),
            "effective_from": UnfoldAdminDateWidget(attrs={"type": "date"}),
            "effective_to": UnfoldAdminDateWidget(attrs={"type": "date"}),
            "required_total_credit_points": UnfoldAdminIntegerFieldWidget(
                attrs={"min": 0, "step": 1}
            ),
            "notes": WysiwygWidget(),
        }

    def __init__(self, *args, **kwargs):
        """
        Attach the crispy FormHelper so the Unfold template can render
        the form using the Unfold crispy layout.
        """
        super().__init__(*args, **kwargs)
        self.helper = PoRuleSetFormHelper()
