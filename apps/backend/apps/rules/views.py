"""
Views for the "Rules Studio" (PO Rule Set + Metric authoring UI).

This module provides:

- AddPoRuleSetView:
    A wizard-style view that the admin uses for creating a new PoRuleSet
    together with its Metrics in a single page.

- create_metrics:
    HTMX endpoint that creates the initial Metric inline formset once the
    user selects a PO version in the wizard.

- metric_empty_row:
    HTMX endpoint that returns a single empty Metric card/row when the user
    clicks "Add metric" in the UI.

All views are designed to work together with:
- `add_wizard.html`
- `includes/metric_formset.html`
- `includes/metric_form.html`
and the custom JavaScript `metric_inline.js`.
"""

import logging

from django.forms import inlineformset_factory
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import mark_safe
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView
from django.db import transaction

from unfold.views import UnfoldModelAdminViewMixin

from apps.catalog.models import POVersion
from .admin_forms import (
    MetricInlineForm,
    PoRuleSetForm as AddPoRuleSetForm,
    ConstraintInlineForm,
    ExamRuleInlineForm,
)
from .models import Metric, PoRuleSet, Constraint, ExamRule

logger = logging.getLogger("rules.debug")


class AddPoRuleSetView(UnfoldModelAdminViewMixin, TemplateView):
    """
    Wizard-like view used by PoRuleSetAdmin.add_view.

    This view wraps the "create PoRuleSet" flow into a single page that:
    - Renders the PoRuleSet header form (PO version, status, dates, notes).
    - Dynamically loads Metric inline forms after the user selects a PO
      version (via the `create_metrics` HTMX endpoint).
    - Validates and saves the PoRuleSet and all Metrics in one transaction.

    GET
    ---
    - Renders an empty PoRuleSet form.
    - No Metrics are rendered initially; the metrics area is an empty box that
      will be filled by `create_metrics` when `po_version` changes.

    POST
    ----
    - Validates the PoRuleSet form.
    - If valid, builds an unsaved PoRuleSet instance to determine `po_version`.
    - Binds a Metric inline formset to this unsaved instance, using the same
      `po_version` to drive Metric field choices (e.g. bucket queryset).
    - If both are valid:
        * Save PoRuleSet + Metrics atomically.
        * Redirect to the normal admin change view for the newly created ruleset.
    - If anything is invalid:
        * Re-render `add_wizard.html` with the bound form + Metric formset HTML.
    """

    title = _("Create PO Rule Set")
    permission_required = ("rules.add_poruleset",)
    template_name = "add_wizard.html"

    # ------------------------------------------------------------------
    # Helper: build the Metric inline formset class
    # ------------------------------------------------------------------
    def get_metric_formset_class(self):
        """
        Return the inline formset class used for authoring Metrics
        under a PoRuleSet in the wizard.

        The formset uses `MetricInlineForm`, which handles:
        - Bucket queryset restricted to PO version.
        - Custom selector handling (selector_params JSON).
        """
        return inlineformset_factory(
            PoRuleSet,
            Metric,
            form=MetricInlineForm,
            extra=0,
            can_delete=True,
        )

    def get_constraint_formset_class(self):
        """
        Return the inline formset class used for authoring Constraints
        under a PoRuleSet in the wizard.
        """
        return inlineformset_factory(
            PoRuleSet,
            Constraint,
            form=ConstraintInlineForm,
            extra=0,
            can_delete=True,
        )

    def get_examrule_formset_class(self):
        return inlineformset_factory(
            PoRuleSet,
            ExamRule,
            form=ExamRuleInlineForm,
            extra=0,
            can_delete=True,
        )

    # ------------------------------------------------------------------
    # Base context (shared by GET and POST)
    # ------------------------------------------------------------------
    def get_context_data(self, **kwargs):
        """
        Base context used by the wizard template.

        Expects optional keys:
        - form: a PoRuleSet form instance (bound or unbound).
        - metrics_html: pre-rendered HTML of the Metric formset
          (used when re-rendering after POST with errors).
        """
        context = super().get_context_data(**kwargs)

        form = kwargs.get("form")
        if form is None:
            form = AddPoRuleSetForm()

        context["form"] = form
        context["po_ruleset_form_helper"] = form.helper

        # Optional metric formset HTML (used primarily on POST with errors)
        metrics_html = kwargs.get("metrics_html")
        if metrics_html:
            context["metrics_html"] = mark_safe(metrics_html)

        return context

    # ------------------------------------------------------------------
    # GET: show wizard skeleton (metrics come via HTMX)
    # ------------------------------------------------------------------
    def get(self, request, *args, **kwargs):
        """
        Render an empty PoRuleSet form and an empty metrics placeholder.

        The metrics area is populated only when the user selects a PO version,
        triggering an HTMX call to `create_metrics`.
        """
        context = self.get_context_data()
        return self.render_to_response(context)

    # ------------------------------------------------------------------
    # POST: validate + save ruleset + metrics
    # ------------------------------------------------------------------
    def post(self, request, *args, **kwargs):
        MetricFormSet = self.get_metric_formset_class()
        ConstraintFormSet = self.get_constraint_formset_class()
        ExamRuleFormSet = self.get_examrule_formset_class()
        form = AddPoRuleSetForm(request.POST)
        html = None

        if form.is_valid():
            # Unsaved ruleset instance (we need po_version)
            ruleset = form.save(commit=False)
            po_version = ruleset.po_version

            metric_formset = MetricFormSet(
                request.POST,
                instance=ruleset,
                prefix="metrics",
                form_kwargs={"po_version": po_version},
            )
            constraint_formset = ConstraintFormSet(
                request.POST,
                instance=ruleset,
                prefix="constraints",
            )
            examrule_formset = ExamRuleFormSet(
                request.POST,
                instance=ruleset,
                prefix="examrules",
                form_kwargs={"po_version": po_version},
            )

            metrics_valid = metric_formset.is_valid()
            constraints_valid = constraint_formset.is_valid()
            examrules_valid = examrule_formset.is_valid()

            if metrics_valid and constraints_valid and examrules_valid:

                with transaction.atomic():
                    ruleset.save()

                    # TODO check if this works if not remove it
                    # _______________________
                    metric_formset.instance = ruleset
                    constraint_formset.instance = ruleset
                    examrule_formset.instance = ruleset
                    # _______________________

                    metric_formset.save()
                    constraint_formset.save()
                    examrule_formset.save()

                opts = PoRuleSet._meta
                change_url = reverse(
                    f"admin:{opts.app_label}_{opts.model_name}_change",
                    args=[ruleset.pk],
                )
                return redirect(change_url)

            # Re-render with both formsets (one or both invalid)
            metrics_html = render_to_string(
                "includes/metric_formset.html",
                {
                    "formset": metric_formset,
                    "po_version": po_version,
                },
                request=request,
            )
            constraint_html = render_to_string(
                "includes/constraint_formset.html",
                {
                    "formset": constraint_formset,
                    "po_version": po_version,
                },
                request=request,
            )
            examrule_html = render_to_string(
                "includes/examrule_formset.html",
                {
                    "formset": examrule_formset,
                    "po_version": po_version,
                    "ruleset": ruleset,
                },
                request=request,
            )
            html = metrics_html + constraint_html + examrule_html

        else:
            # Parent form invalid → rebuild formsets so input is not lost
            MetricFormSet = self.get_metric_formset_class()
            ConstraintFormSet = self.get_constraint_formset_class()
            ExamRuleFormSet = self.get_examrule_formset_class()

            po_version = None
            po_version_id = request.POST.get("po_version")

            if po_version_id:
                try:
                    from apps.catalog.models import POVersion

                    po_version = POVersion.objects.get(pk=po_version_id)
                except POVersion.DoesNotExist:
                    po_version = None

            ruleset = PoRuleSet(po_version=po_version) if po_version else PoRuleSet()

            metric_formset = MetricFormSet(
                request.POST,
                instance=ruleset,
                prefix="metrics",
                form_kwargs={"po_version": po_version},
            )
            constraint_formset = ConstraintFormSet(
                request.POST,
                instance=ruleset,
                prefix="constraints",
            )
            examrule_formset = ExamRuleFormSet(
                request.POST,
                instance=ruleset,
                prefix="examrules",
                form_kwargs={"po_version": po_version},
            )

            metrics_html = render_to_string(
                "includes/metric_formset.html",
                {
                    "formset": metric_formset,
                    "po_version": po_version,
                },
                request=request,
            )
            constraint_html = render_to_string(
                "includes/constraint_formset.html",
                {
                    "formset": constraint_formset,
                    "po_version": po_version,
                },
                request=request,
            )
            examrule_html = render_to_string(
                "includes/examrule_formset.html",
                {
                    "formset": examrule_formset,
                    "po_version": po_version,
                    "ruleset": ruleset,
                },
                request=request,
            )
            html = metrics_html + constraint_html + examrule_html

        context = self.get_context_data(form=form, metrics_html=html)
        return self.render_to_response(context)


# ----------------------------------------------------------------------
# HTMX endpoint: initial Metric formset after PO version selection
# ----------------------------------------------------------------------
def create_metrics(request):
    """
    HTMX endpoint to create the initial Metric inline formset when a
    user selects a PO version in the wizard.

    Input (via GET or POST)
    -----------------------
    - po_version:     primary key of POVersion
    - po_version_code (optional): fallback lookup by code

    Behaviour
    ---------
    - Resolve the POVersion instance.
    - Build an inline Metric formset bound to a *dummy* PoRuleSet instance
      that has only `po_version` filled.
    - Render and return `includes/metric_formset.html`.
    - Attach an `HX-Trigger: metrics-formset-loaded` header so that
      frontend JS can react if needed.
    """
    po_version_id = request.GET.get("po_version") or request.POST.get("po_version")
    po_version_code = request.GET.get("po_version_code") or request.POST.get(
        "po_version_code"
    )

    po_version = None
    if po_version_id:
        try:
            po_version = POVersion.objects.get(pk=po_version_id)
        except POVersion.DoesNotExist:
            po_version = None
    elif po_version_code:
        po_version = POVersion.objects.filter(code=po_version_code).first()
    
    logger.debug(
        "create_metrics called with po_version_id=%s po_version_code=%s resolved to po_version=%s",
        po_version_id,
        po_version_code,
        po_version,
    )

    if not po_version:
        safe_params = {k: request.GET.get(k) for k in ["po_version", "po_version_code"]}
        logger.debug(
            "create_metrics called without a valid PO version. Params: %s",
            safe_params,
        )
        return render(
            request,
            "includes/metric_formset.html",
            {"formset": None, "po_version": None},
        )

    MetricFormSet = inlineformset_factory(
        PoRuleSet,
        Metric,
        form=MetricInlineForm,
        extra=0,
        can_delete=True,
    )
    ConstraintFormSet = inlineformset_factory(
        PoRuleSet,
        Constraint,
        form=ConstraintInlineForm,
        extra=0,
        can_delete=True,
    )
    ExamRuleFormSet = inlineformset_factory(
        PoRuleSet,
        ExamRule,
        form=ExamRuleInlineForm,
        extra=0,
        can_delete=True,
    )

    ruleset_instance = PoRuleSet(po_version=po_version)

    metric_formset = MetricFormSet(
        instance=ruleset_instance,
        queryset=Metric.objects.none(),
        prefix="metrics",
        form_kwargs={"po_version": po_version},
    )
    constraint_formset = ConstraintFormSet(
        instance=ruleset_instance,
        queryset=Constraint.objects.none(),
        prefix="constraints",
    )
    examrule_formset = ExamRuleFormSet(
        instance=ruleset_instance,
        queryset=ExamRule.objects.none(),
        prefix="examrules",
        form_kwargs={"po_version": po_version},
    )

    metrics_html = render_to_string(
        "includes/metric_formset.html",
        {"formset": metric_formset, "po_version": po_version},
        request=request,
    )
    constraints_html = render_to_string(
        "includes/constraint_formset.html",
        {"formset": constraint_formset, "po_version": po_version},
        request=request,
    )
    examrules_html = render_to_string(
        "includes/examrule_formset.html",
        {
            "formset": examrule_formset,
            "po_version": po_version,
            "ruleset": ruleset_instance,
        },
        request=request,
    )

    # Single response dropped into #metrics-container containing Step 2 + Step 3.
    html = metrics_html + constraints_html + examrules_html

    response = HttpResponse(html)
    response["HX-Trigger"] = "metrics-formset-loaded"
    return response


# ----------------------------------------------------------------------
# HTMX endpoint: return a single empty Metric card
# ----------------------------------------------------------------------
def metric_empty_row(request):
    prefix = request.GET.get("prefix", "metrics")
    total_key = f"{prefix}-TOTAL_FORMS"
    total_forms = int(request.GET.get(total_key, "0"))
    next_index = total_forms

    po_id = request.GET.get("po_id")
    po_version = get_object_or_404(POVersion, pk=po_id) if po_id else None

    MetricFormSet = inlineformset_factory(
        PoRuleSet,
        Metric,
        form=MetricInlineForm,
        extra=1,
        can_delete=True,
    )

    # dummy parent instance (not saved)
    ruleset_instance = PoRuleSet(po_version=po_version)

    # build a real formset so empty_form includes DELETE + id fields
    formset = MetricFormSet(
        instance=ruleset_instance,
        queryset=Metric.objects.none(),
        prefix=prefix,
        form_kwargs={"po_version": po_version},
    )

    form = formset.empty_form
    form.prefix = f"{prefix}-{next_index}"  # metrics-0, metrics-1, ...

    display_index = next_index + 1

    row_html = render_to_string(
        "includes/metric_form.html",
        {
            "form": form,
            "index": display_index,
            "ruleset": None,
            "formset_prefix": prefix,
        },
        request=request,
    )

    oob_html = (
        f'<input type="hidden" name="{total_key}" '
        f'id="id_{total_key}" value="{total_forms + 1}" hx-swap-oob="true">'
    )

    return HttpResponse(row_html + oob_html)


def constraint_empty_row(request):
    import logging

    logger = logging.getLogger("rules.debug")

    prefix = request.GET.get("prefix", "constraints")
    total_key = f"{prefix}-TOTAL_FORMS"
    total_forms = int(request.GET.get(total_key, "0"))
    next_index = total_forms

    po_id = request.GET.get("po_id")
    po_version = get_object_or_404(POVersion, pk=po_id) if po_id else None

    logger.debug(
        "[constraint_empty_row] prefix=%s total_forms=%s next_index=%s po_id=%s",
        prefix,
        total_forms,
        next_index,
        po_id,
    )

    ConstraintFormSet = inlineformset_factory(
        PoRuleSet,
        Constraint,
        form=ConstraintInlineForm,
        extra=1,
        can_delete=True,
    )

    ruleset_instance = PoRuleSet(po_version=po_version)

    formset = ConstraintFormSet(
        instance=ruleset_instance,
        queryset=Constraint.objects.none(),
        prefix=prefix,
    )

    form = formset.empty_form
    form.prefix = f"{prefix}-{next_index}"

    logger.debug(
        "[constraint_empty_row] created empty_form with prefix=%s fields=%s",
        form.prefix,
        list(form.fields.keys()),
    )

    display_index = next_index + 1

    row_html = render_to_string(
        "includes/constraint_form.html",
        {
            "form": form,
            "index": display_index,
            "ruleset": None,
            "formset_prefix": prefix,
        },
        request=request,
    )

    oob_html = (
        f'<input type="hidden" name="{total_key}" '
        f'id="id_{total_key}" value="{total_forms + 1}" hx-swap-oob="true">'
    )

    logger.debug(
        "[constraint_empty_row] returning HTML + OOB TOTAL_FORMS=%s", total_forms + 1
    )

    return HttpResponse(row_html + oob_html)


def examrule_empty_row(request):
    prefix = request.GET.get("prefix", "examrules")
    total_key = f"{prefix}-TOTAL_FORMS"
    total_forms = int(request.GET.get(total_key, "0"))
    next_index = total_forms

    po_id = request.GET.get("po_id")
    po_version = get_object_or_404(POVersion, pk=po_id) if po_id else None

    ExamRuleFormSet = inlineformset_factory(
        PoRuleSet,
        ExamRule,
        form=ExamRuleInlineForm,
        extra=1,
        can_delete=True,
    )

    ruleset_instance = PoRuleSet(po_version=po_version)

    formset = ExamRuleFormSet(
        instance=ruleset_instance,
        queryset=ExamRule.objects.none(),
        prefix=prefix,
        form_kwargs={"po_version": po_version},
    )

    form = formset.empty_form
    form.prefix = f"{prefix}-{next_index}"
    display_index = next_index + 1

    row_html = render_to_string(
        "includes/examrule_form.html",
        {
            "form": form,
            "index": display_index,
            "ruleset": None,
            "formset_prefix": prefix,
        },
        request=request,
    )

    # OOB bump TOTAL_FORMS (same trick you use for constraints)
    oob_html = (
        f'<input type="hidden" name="{total_key}" '
        f'id="id_{total_key}" value="{total_forms + 1}" hx-swap-oob="true">'
    )
    return HttpResponse(row_html + oob_html)
