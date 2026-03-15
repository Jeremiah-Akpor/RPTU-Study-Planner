"""
Admin integration for PoRuleSet + Metrics ("Rules Studio").

Responsibilities
----------------
- Provide a wizard-like UI for creating and editing PoRuleSet objects
  using a custom Unfold template (`add_wizard.html`).
- Attach a Metric inline formset with a rich "Custom Selector" UI.
- Expose per-row actions (Activate / Set draft) and bulk actions for status.
- Register extra URLs for the wizard add view and for dynamic metric row
  creation (`metric_empty_row`).
"""

import json
import logging

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db import models, transaction
from django.forms import Textarea, inlineformset_factory
from django.shortcuts import redirect
from django.template.loader import render_to_string
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _

from unfold.decorators import action


from apps.core.admin import AdminModelTemplateAdmin
from apps.rules.views import (
    AddPoRuleSetView,
    metric_empty_row,
    constraint_empty_row,
    examrule_empty_row,
)
from .admin_forms import (
    PoRuleSetForm,
    MetricInlineForm,
    ConstraintInlineForm,
    ExamRuleInlineForm,
)
from .models import PoRuleSet, Metric, Constraint, ExamRule


logger = logging.getLogger("rules.debug")


# Optional: how JSON/Text fields should render in inline forms
# (not currently used by PoRuleSetAdmin, but kept for consistency / future inlines).
INLINE_FORMFIELD_OVERRIDES = {
    models.JSONField: {"widget": Textarea(attrs={"rows": 10, "cols": 100})},
    models.TextField: {"widget": Textarea(attrs={"rows": 4, "cols": 100})},
}


def _url_name(model, action_suffix: str) -> str:
    """
    Build a namespaced URL name for custom admin views.

    Example
    -------
    >>> _url_name(PoRuleSet, "add_wizard")
    'rules_poruleset_add_wizard'
    """
    return f"{model._meta.app_label}_{model._meta.model_name}_{action_suffix}"


@admin.register(PoRuleSet)
class PoRuleSetAdmin(AdminModelTemplateAdmin):
    """
    Admin configuration for PoRuleSet with a custom "Rules Studio" UI.

    Key features
    ------------
    - Uses `add_wizard.html` for both add and change views.
    - Integrates a Metric inline formset with a custom selector builder.
    - Adds per-row "Activate" / "Set draft" buttons.
    - Adds bulk actions to toggle status of multiple rulesets.
    """

    list_display = (
        "po_version",
        "status",
        "effective_from",
        "effective_to",
        "required_total_credit_points",
        "updated_at",
        "row_actions",
    )
    list_filter = ("po_version", "status")
    search_fields = ("po_version__code", "notes")
    ordering = ("-effective_from", "-updated_at")
    actions = ["activate_ruleset", "set_draft"]

    # ---------------------------------------------------------------------
    # Per-row action buttons in the changelist
    # ---------------------------------------------------------------------
    @admin.display(description=_("Actions"))
    def row_actions(self, obj: PoRuleSet):
        """
        Render small action buttons in the changelist row.

        - If the ruleset is active, show a "Set draft" button.
        - Otherwise, show an "Activate" button.
        """
        if obj.status == "active":
            url = reverse(
                f"admin:{obj._meta.app_label}_{obj._meta.model_name}_draft",
                args=[obj.pk],
            )
            return mark_safe(f'<a class="button" href="{url}">{_("Set draft")}</a>')
        else:
            url = reverse(
                f"admin:{obj._meta.app_label}_{obj._meta.model_name}_activate",
                args=[obj.pk],
            )
            return mark_safe(f'<a class="button" href="{url}">{_("Activate")}</a>')

    # ---------------------------------------------------------------------
    # Bulk actions (changelist actions)
    # ---------------------------------------------------------------------
    @action(description=_("Activate selected ruleset(s)"))
    def activate_ruleset(self, request, queryset):
        """
        Bulk action to activate one or more PoRuleSets.

        Behaviour
        ---------
        - For each PO version:
          * Set all currently active rulesets to draft.
          * Set all selected rulesets to active.
        """
        if not self.has_change_permission(request):
            raise PermissionDenied

        by_po = {}
        for rs in queryset.select_related("po_version"):
            by_po.setdefault(rs.po_version_id, []).append(rs)

        updated = 0
        with transaction.atomic():
            for po_id, rulesets in by_po.items():
                PoRuleSet.objects.filter(po_version_id=po_id, status="active").update(
                    status="draft"
                )
                for rs in rulesets:
                    if rs.status != "active":
                        rs.status = "active"
                        rs.save(update_fields=["status"])
                        updated += 1

        self.message_user(
            request,
            _("Activated %(count)d ruleset(s).") % {"count": updated},
        )

    @action(description=_("Set selected to draft"))
    def set_draft(self, request, queryset):
        """
        Bulk action to set selected rulesets to 'draft'.
        """
        if not self.has_change_permission(request):
            raise PermissionDenied

        updated = queryset.exclude(status="draft").update(status="draft")
        self.message_user(
            request,
            _("Set %(count)d ruleset(s) to draft.") % {"count": updated},
        )

    # ---------------------------------------------------------------------
    # Extra URLs for wizard + per-row status toggles + metric row endpoint
    # ---------------------------------------------------------------------
    def get_urls(self):
        """
        Add custom URLs on top of the standard admin URLs:

        - add/wizard/              → AddPoRuleSetView (wizard-style create)
        - <pk>/activate/           → activate_view
        - <pk>/draft/              → draft_view
        - studio/metric-empty-row/ → metric_empty_row (HTMX adds a new metric card)
        """
        urls = super().get_urls()

        add_wizard = self.admin_site.admin_view(
            AddPoRuleSetView.as_view(model_admin=self)
        )

        custom_urls = [
            path(
                "add/wizard/",
                add_wizard,
                name=_url_name(self.model, "add_wizard"),
            ),
            path(
                "<int:pk>/activate/",
                self.admin_site.admin_view(self.activate_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_activate",
            ),
            path(
                "<int:pk>/draft/",
                self.admin_site.admin_view(self.draft_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_draft",
            ),
            path(
                "studio/metric-empty-row/",
                self.admin_site.admin_view(metric_empty_row),
                name="poruleset_metric_empty_row",
            ),
            path(
                "studio/constraint-empty-row/",
                self.admin_site.admin_view(constraint_empty_row),
                name="poruleset_constraint_empty_row",
            ),
            path(
                "studio/examrule-empty-row/",
                self.admin_site.admin_view(examrule_empty_row),
                name="poruleset_examrule_empty_row",
            ),
        ]
        return custom_urls + urls

    # ---------------------------------------------------------------------
    # Override add → always go through the wizard view
    # ---------------------------------------------------------------------
    def add_view(self, request, form_url="", extra_context=None):
        """
        Use the custom AddPoRuleSetView for adding new PoRuleSets.

        The wizard view:
        - Renders `add_wizard.html`.
        - Provides PoRuleSetForm + an initial Metric formset.
        """
        if not self.has_add_permission(request):
            raise PermissionDenied

        extra_context = extra_context or {}
        wizard_view = self.admin_site.admin_view(
            AddPoRuleSetView.as_view(model_admin=self)
        )
        return wizard_view(request, extra_context=extra_context)

    # ---------------------------------------------------------------------
    # Custom change view → use same wizard template for editing
    # ---------------------------------------------------------------------
    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        """
        Custom change view that reuses the wizard template for editing
        an existing PoRuleSet together with its Metrics and Constraints.

        Behaviour
        ---------
        - GET:
            * Render PoRuleSetForm bound to the existing instance.
            * Render MetricFormSet + ConstraintFormSet as collapsible cards.
        - POST:
            * Validate parent form + both formsets.
            * On success: save everything in one transaction and redirect back
              to the change page (to avoid resubmission).
            * On error: re-render the wizard template with validation messages.
        """
        opts = self.model._meta
        obj = self.get_object(request, object_id)

        if obj is None:
            # Fallback to default behaviour if the object does not exist
            return super().changeform_view(
                request,
                object_id=object_id,
                form_url=form_url,
                extra_context=extra_context,
            )

        # ------------------------------------------------------------------
        # Inline formset classes (Metrics + Constraints)
        # ------------------------------------------------------------------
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

        # ------------------------------------------------------------------
        # POST: validate + save ruleset + metrics + constraints
        # ------------------------------------------------------------------
        if request.method == "POST":
            form = PoRuleSetForm(request.POST, instance=obj)

            metric_formset = MetricFormSet(
                request.POST,
                instance=obj,
                prefix="metrics",
                form_kwargs={"po_version": obj.po_version},
            )
            constraint_formset = ConstraintFormSet(
                request.POST,
                instance=obj,
                prefix="constraints",
            )
            examrule_formset = ExamRuleFormSet(
                request.POST or None,
                instance=obj,
                prefix="examrules",
                form_kwargs={"po_version": obj.po_version},
            )

            # TODO: Modify the logging level to INFO or remove before deploying to production
            logger.debug(
                "[changeform_view] POST raw DELETE flags: %s",
                {k: v for k, v in request.POST.items() if k.endswith("-DELETE")},
            )

            logger.debug(
                "[changeform_view] POST management: %s",
                {
                    "TOTAL_FORMS": request.POST.get("constraints-TOTAL_FORMS"),
                    "INITIAL_FORMS": request.POST.get("constraints-INITIAL_FORMS"),
                    "MIN_NUM_FORMS": request.POST.get("constraints-MIN_NUM_FORMS"),
                    "MAX_NUM_FORMS": request.POST.get("constraints-MAX_NUM_FORMS"),
                },
            )

            form_valid = form.is_valid()
            metrics_valid = metric_formset.is_valid()
            constraints_valid = constraint_formset.is_valid()
            examrules_valid = examrule_formset.is_valid()

            if constraints_valid:
                for f in constraint_formset.forms:
                    logger.debug(
                        "[changeform_view] constraint form prefix=%s DELETE=%s cleaned_keys=%s",
                        f.prefix,
                        getattr(f, "cleaned_data", {}).get("DELETE"),
                        list(getattr(f, "cleaned_data", {}).keys()),
                    )

            # TODO: Modify the logging level to INFO or remove before deploying to production

            logger.debug(
                "PoRuleSet change POST: form_valid=%s, metrics_valid=%s, constraints_valid=%s",
                form_valid,
                metrics_valid,
                constraints_valid,
            )
            logger.debug(
                "[changeform_view] POST received: ruleset_id=%s",
                obj.pk,
            )

            logger.debug(
                "[changeform_view] metric forms: TOTAL=%s INITIAL=%s",
                metric_formset.total_form_count(),
                metric_formset.initial_form_count(),
            )

            logger.debug(
                "[changeform_view] constraint forms: TOTAL=%s INITIAL=%s",
                constraint_formset.total_form_count(),
                constraint_formset.initial_form_count(),
            )

            if not constraint_formset.is_valid():
                logger.debug(
                    "[changeform_view] constraint_formset errors=%s non_form_errors=%s",
                    constraint_formset.errors,
                    constraint_formset.non_form_errors(),
                )

            if form_valid and metrics_valid and constraints_valid and examrules_valid:
                logger.debug(
                    "[changeform_view] constraint form prefix=%s cleaned_data=%s",
                    form.prefix,
                    getattr(form, "cleaned_data", None),
                )
                logger.debug(
                    "[changeform_view] examrule_formset errors=%s non_form_errors=%s",
                    examrule_formset.errors,
                    examrule_formset.non_form_errors(),
                )
                try:
                    with transaction.atomic():
                        form.save()
                        metric_formset.save()
                        constraint_formset.save()
                        examrule_formset.save()
                except Exception:
                    logger.exception(
                        "Error while saving PoRuleSet + Metrics/Constraints (pk=%s)",
                        obj.pk,
                    )
                    form.add_error(
                        None,
                        _(
                            "An unexpected error occurred while saving metrics or "
                            "constraints or exam rules. Please check the server logs."
                        ),
                    )
                else:
                    change_url = reverse(
                        f"admin:{opts.app_label}_{opts.model_name}_change",
                        args=[obj.pk],
                    )
                    return redirect(change_url)

            # Either the main form or one of the formsets failed validation.
            metrics_html = render_to_string(
                "includes/metric_formset.html",
                {
                    "formset": metric_formset,
                    "po_version": obj.po_version,
                    "ruleset": obj,
                },
                request=request,
            ) + render_to_string(
                "includes/constraint_formset.html",
                {
                    "formset": constraint_formset,
                    "po_version": obj.po_version,
                    "ruleset": obj,
                },
                request=request,
            ) + render_to_string(
                "includes/examrule_formset.html",
                {
                    "formset": examrule_formset,
                    "po_version": obj.po_version,
                    "ruleset": obj,
                },
                request=request,
            )

        # ------------------------------------------------------------------
        # GET: render form + inline formsets
        # ------------------------------------------------------------------
        else:
            form = PoRuleSetForm(instance=obj)

            metric_formset = MetricFormSet(
                instance=obj,
                prefix="metrics",
                form_kwargs={"po_version": obj.po_version},
            )
            constraint_formset = ConstraintFormSet(
                instance=obj,
                prefix="constraints",
            )
            examrule_formset = ExamRuleFormSet(
                instance=obj,
                prefix="examrules",
                form_kwargs={"po_version": obj.po_version},
            )


            metrics_html = render_to_string(
                "includes/metric_formset.html",
                {
                    "formset": metric_formset,
                    "po_version": obj.po_version,
                    "ruleset": obj,
                },
                request=request,
            ) + render_to_string(
                "includes/constraint_formset.html",
                {
                    "formset": constraint_formset,
                    "po_version": obj.po_version,
                    "ruleset": obj,
                },
                request=request,
            ) + render_to_string(
                "includes/examrule_formset.html",
                {
                    "formset": examrule_formset,
                    "po_version": obj.po_version,
                    "ruleset": obj,
                },
                request=request,
            )

        # ------------------------------------------------------------------
        # Shared context for GET/POST → wizard template
        # ------------------------------------------------------------------
        context = {
            **self.admin_site.each_context(request),
            "opts": opts,
            "original": obj,
            "title": str(obj),
            "form": form,
            "po_ruleset_form_helper": form.helper,
            "metrics_html": mark_safe(metrics_html),
            "has_view_permission": self.has_view_permission(request, obj),
            "has_change_permission": self.has_change_permission(request, obj),
            "has_add_permission": self.has_add_permission(request),
            "has_delete_permission": self.has_delete_permission(request, obj),
            "save_as": self.save_as,
            "show_save": True,
        }

        if extra_context:
            context.update(extra_context)

        # Reuse the same wizard template as the "add" view
        return TemplateResponse(request, "add_wizard.html", context)

    # ---------------------------------------------------------------------
    # Small helpers for per-row Activate/Draft views
    # ---------------------------------------------------------------------
    def _redirect_back(self, request, obj):
        """
        Redirect back to the referring page or to the PoRuleSet changelist.
        """
        return redirect(
            request.META.get("HTTP_REFERER")
            or reverse(f"admin:{obj._meta.app_label}_{obj._meta.model_name}_changelist")
        )

    def _deactivate_siblings(self, obj: PoRuleSet):
        """
        Deactivate all other active rulesets for the same PO version.
        """
        PoRuleSet.objects.filter(po_version=obj.po_version, status="active").exclude(
            pk=obj.pk
        ).update(status="draft")

    def activate_view(self, request, pk: int):
        """
        Per-row view: set this PoRuleSet to active and deactivate siblings.
        """
        obj = PoRuleSet.objects.select_related("po_version").get(pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied

        with transaction.atomic():
            self._deactivate_siblings(obj)
            if obj.status != "active":
                obj.status = "active"
                obj.save(update_fields=["status"])

        self.message_user(
            request,
            _("Activated ruleset for %(po)s.") % {"po": obj.po_version},
        )
        return self._redirect_back(request, obj)

    def draft_view(self, request, pk: int):
        """
        Per-row view: set this PoRuleSet to 'draft'.
        """
        obj = PoRuleSet.objects.get(pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied

        if obj.status != "draft":
            obj.status = "draft"
            obj.save(update_fields=["status"])
            self.message_user(
                request,
                _("Set ruleset to draft for %(po)s.") % {"po": obj.po_version},
            )
        else:
            self.message_user(request, _("Already draft."))

        return self._redirect_back(request, obj)

    # ---------------------------------------------------------------------
    # Read-only protection for active rulesets
    # ---------------------------------------------------------------------
    def get_readonly_fields(self, request, obj=None):
        """
        When a PoRuleSet is active, lock all its fields in the admin form.

        The status itself can still be changed via the per-row buttons or bulk
        actions, but the main form becomes read-only to avoid accidental edits
        of "live" rules.
        """
        if obj and obj.status == "active":
            return [f.name for f in self.model._meta.fields]
        return super().get_readonly_fields(request, obj)
