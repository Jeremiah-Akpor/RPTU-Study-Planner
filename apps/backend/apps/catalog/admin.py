from django.contrib import admin, messages
from django.shortcuts import render
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.models import User, Group
from django.db import models
from django import forms
from django.http import HttpResponseRedirect, HttpRequest
from django.shortcuts import redirect
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.template.response import TemplateResponse
from django.urls import path, reverse_lazy
from django.utils.translation import gettext_lazy as _


from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm
from unfold.admin import ModelAdmin
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.widgets import UnfoldAdminDateWidget,UnfoldAdminIntegerFieldWidget
from apps.core.admin import AdminModelTemplateAdmin
from unfold.decorators import action


from .models import *

# Unregister the original User and Group admin

admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    """
    Custom admin interface for the `User` model using `unfold` for enhanced forms.
    """

    # Forms loaded from `unfold.forms`
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    """
    Custom admin interface for the `Group` model using `unfold`.
    """

    pass


@admin.register(Program)
class ProgramAdmin(AdminModelTemplateAdmin):
    """
    Admin interface for the `Program` model.

    This class defines how `Program` objects are displayed and managed in the Django admin.
    It provides a clean, searchable, and sortable list view of programs.

    Attributes:
        list_display (tuple): Fields to show in the list view.
        search_fields (tuple): Fields to enable search functionality on.
        ordering (tuple): The default sorting for the list.
    """

    list_display = ("code", "name", "created_at", "updated_at")
    search_fields = ("code", "name")
    ordering = ("code",)


@admin.register(POVersion)
class POVersionAdmin(AdminModelTemplateAdmin):
    """
    Admin interface for the `POVersion` model.

    This class provides advanced filtering, searching, and date-based navigation
    for examination regulation versions.

    Attributes:
        list_display (tuple): Fields to show in the list view.
        list_filter (tuple): Fields to create filtering options in the sidebar.
        search_fields (tuple): Fields to enable search on, including related model fields.
        ordering (tuple): The default sort order, showing the latest versions first.
        date_hierarchy (str): Enables a date-based drill-down navigation bar.
        list_select_related (tuple): Optimizes database queries for related models.
    """

    list_display = (
        "code",
        "program",
        "effective_from",
        "effective_to",
        "status",
        "created_at",
        "updated_at",
    )
    list_filter = ("status", "program")
    search_fields = ("code", "program__code", "program__name")
    ordering = ("-effective_from",)
    date_hierarchy = "effective_from"
    list_select_related = ("program",)
    readonly_fields = ("code",)
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        },
        models.DateField: {
            "widget": UnfoldAdminDateWidget(attrs={"type": "date"}),
        },
    }


@admin.register(Bucket)
class BucketAdmin(AdminModelTemplateAdmin):
    """Global bucket definitions."""

    list_display = ("key", "name_de", "name_en", "program", "created_at", "updated_at")
    search_fields = ("key", "name_de", "name_en", "program__code", "program__name")
    ordering = ("key",)
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        }
    }


@admin.register(PoBucket)
class PoBucketAdmin(AdminModelTemplateAdmin):
    """PO-specific bucket placements."""

    list_display = (
        "bucket_key",
        "po_version",
        "bucket_type",
        "parent_key",
        "sort_order",
        "created_at",
        "updated_at",
    )
    list_filter = ("po_version__program", "po_version")
    search_fields = (
        "bucket__key",
        "bucket__name_de",
        "bucket__name_en",
        "po_version__code",
        "po_version__program__code",
        "po_version__program__name",
    )
    ordering = ("po_version__code", "sort_order", "bucket__key")
    list_select_related = ("po_version", "po_version__program", "bucket", "parent", "parent__bucket")
    autocomplete_fields = ("bucket", "po_version", "parent")
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        }
    }

    @admin.display(ordering="bucket__key", description="Bucket")
    def bucket_key(self, obj):
        return getattr(obj.bucket, "key", None)

    @admin.display(ordering="parent__bucket__key", description="Parent bucket")
    def parent_key(self, obj):
        parent = getattr(obj, "parent", None)
        return getattr(getattr(parent, "bucket", None), "key", None)


@admin.register(Specialization)
class SpecializationAdmin(AdminModelTemplateAdmin):
    """
    Admin interface for the `Specialization` model.

    This class manages specializations, providing key fields for list display and search.

    Attributes:
        list_display (tuple): Fields to show in the list view.
        search_fields (tuple): Fields to enable searching on.
        ordering (tuple): The default sort order for the list.
    """

    list_display = (
        "key",
        "name_de",
        "name_en",
        "specialization_coordinator",
        "program",
        "created_at",
        "updated_at",
    )
    search_fields = ("key", "name_de", "name_en")
    ordering = ("key",)
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        }
    }

@admin.register(POSpecializationOption)
class PosSpecializationRequirementAdmin(AdminModelTemplateAdmin):
    """PO-specific specialization requirements."""

    list_display = (
        "po_version",
        "specialization",
        "created_at",
        "updated_at",
    )
    list_filter = ("po_version__program", "po_version")
    search_fields = (
        "specialization__key",
        "po_version__code",
        "po_version__program__code",
        "po_version__program__name",
    )
    ordering = ("po_version__code", "specialization__key")
    list_select_related = ("po_version", "po_version__program", "specialization")
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        }
    }


@admin.register(Module)
class ModuleAdmin(AdminModelTemplateAdmin):
    """
    Admin interface for the `Module` model.

    This class manages academic modules, providing a clear list view, search, and sorting.

    Attributes:
        list_display (tuple): Fields to show in the list view.
        search_fields (tuple): Fields to enable searching on.
        ordering (tuple): The default sort order for the list.
    """

    list_display = (
        "code",
        "name_de",
        "name_en",
        "credit_points",
        "offered_in",
        "created_at",
        "updated_at",
    )
    search_fields = ("code", "name_de", "name_en")
    ordering = ("code",)


class BulkSemesterChangeForm(forms.Form):
    ws_semester = forms.IntegerField(
        label=_("Winter start semester"),
        min_value=1,
        widget=UnfoldAdminIntegerFieldWidget(),
        required=False,
        help_text=_("Leave blank to keep unchanged."),
    )
    ss_semester = forms.IntegerField(
        label=_("Summer start semester"),
        min_value=1,
        widget=UnfoldAdminIntegerFieldWidget(),
        required=False,
        help_text=_("Leave blank to keep unchanged."),
    )

@admin.register(ModuleBucket)
class ModuleBucketAdmin(AdminModelTemplateAdmin):
    list_display = ("module", "bucket", "ws_semester", "ss_semester", "created_at", "updated_at")
    search_fields = (
        "module__code",
        "module__name_de",
        "module__name_en",
        "bucket__key",
    )
    ordering = ("ws_semester", "ss_semester", "module__name_de", "module__name_en", "bucket__key")
    autocomplete_fields = ("module", "bucket")
    list_select_related = ("module", "bucket")
    
    # Add the action to the changelist
    actions = ["bulk_change_semester"]

    @action(description=_("Change semester for selected items"))
    def bulk_change_semester(self, request: HttpRequest, queryset):
        """
        Bulk action with confirmation form that preserves the selected IDs.
        """
        selected_ids = request.POST.getlist(ACTION_CHECKBOX_NAME)
        select_across = request.POST.get("select_across")

        form = BulkSemesterChangeForm(request.POST or None)

        if request.method == "POST" and request.POST.get("apply"):
            if form.is_valid():
                ws = form.cleaned_data.get("ws_semester")
                ss = form.cleaned_data.get("ss_semester")
                qs = ModuleBucket.objects.filter(pk__in=selected_ids)

                update_kwargs = {}
                if ws:
                    update_kwargs["ws_semester"] = ws
                if ss:
                    update_kwargs["ss_semester"] = ss

                if update_kwargs:
                    count = qs.update(**update_kwargs)
                    messages.success(
                        request,
                        _("{} module bucket(s) updated.").format(count),
                    )
                else:
                    messages.info(request, _("No changes applied (nothing set)."))

                return redirect(reverse_lazy("admin:catalog_modulebucket_changelist"))
        # render confirmation form
        return render(
            request,
            "bulk_semester_change.html",
            {
                "form": form,
                "objects": queryset,
                "selected_ids": selected_ids,
                "select_across": select_across,
                "action_checkbox_name": ACTION_CHECKBOX_NAME,
                "title": _("Change semester for {} items").format(queryset.count()),
                **self.admin_site.each_context(request),
            },
        )


@admin.register(SpecModule)
class SpecModuleAdmin(AdminModelTemplateAdmin):
    """
    Admin interface for the `SpecModule` through model.

    This class manages the links between modules and specializations, using
    autocompletion and optimized query fetching for better performance.

    Attributes:
        autocomplete_fields (tuple): Enables autocompletion for foreign key lookups.
        list_display (tuple): Fields to show in the list view.
        search_fields (tuple): Fields for searching across linked models.
        ordering (tuple): The default sort order.
        list_select_related (tuple): Optimizes database queries for related objects.
    """

    autocomplete_fields = ("specialization", "module")
    list_display = ("specialization", "module", "created_at", "updated_at")
    search_fields = (
        "specialization__key",
        "module__code",
        "module__name_de",
        "module__name_en",
    )
    ordering = ("specialization__key", "module__code")
    list_select_related = ("specialization", "module")
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        }
    }

class DenyListBulkPoVersionForm(forms.Form):
    ids = forms.CharField(widget=forms.HiddenInput)

    po_version = forms.ModelChoiceField(
        queryset=POVersion.objects.all(),
        required=False,              
        empty_label="---------",     
        label=_("PO Version"),
        help_text=_("Pick a PO Version to set on all selected entries. Leave empty to clear."),
    )


@admin.register(DenyList)
class DenyListAdmin(AdminModelTemplateAdmin):
    autocomplete_fields = ("denied_module", "program", "po_version")
    list_display = ("denied_module", "program", "po_version", "reason", "created_at")
    list_filter = ("program", "po_version")
    search_fields = (
        "denied_module__code",
        "denied_module__name_de",
        "denied_module__name_en",
        "reason",
    )
    actions = ["bulk_set_po_version_action"]

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "bulk-set-po-version/",
                self.admin_site.admin_view(self.bulk_set_po_version_view),
                name="catalog_denylist_bulk_set_po_version",
            ),
        ]
        return custom + urls

    @admin.action(description="Bulk set PO Version for selected denylist entries")
    def bulk_set_po_version_action(self, request, queryset):
        selected = request.POST.getlist(ACTION_CHECKBOX_NAME)
        if not selected:
            self.message_user(request, "No items selected.", level=messages.WARNING)
            return None  # stay on page

        ids = ",".join(selected)
        return HttpResponseRedirect(f"bulk-set-po-version/?ids={ids}")

    def bulk_set_po_version_view(self, request):
        ids = request.GET.get("ids") or request.POST.get("ids") or ""
        id_list = [i for i in ids.split(",") if i.strip().isdigit()]

        qs = DenyList.objects.filter(pk__in=id_list).select_related("program", "po_version", "denied_module")

        if request.method == "POST":
            form = DenyListBulkPoVersionForm(request.POST)
            if form.is_valid():
                po = form.cleaned_data["po_version"]

                if po:
                    programs = set(qs.values_list("program_id", flat=True))
                    if len(programs) == 1 and po.program_id not in programs:
                        self.message_user(
                            request,
                            "Chosen PO Version belongs to a different program than the selected entries.",
                            level=messages.ERROR,
                        )
                    else:
                        updated = 0
                        for obj in qs:
                            obj.po_version = po
                            obj.save()
                            updated += 1

                        self.message_user(request, f"Updated {updated} denylist entries.", level=messages.SUCCESS)
                        return HttpResponseRedirect("../")

                # fall through to re-render the form with message
        else:
            form = DenyListBulkPoVersionForm(initial={"ids": ",".join(id_list)})

        # Critical: provide admin/unfold context so the theme renders properly
        context = {
            **self.admin_site.each_context(request),
            "title": "Bulk set PO Version",
            "objects": qs,
            "form": form,
            "opts": self.model._meta,          # admin templates often expect this
            "app_label": self.model._meta.app_label,
        }
        return TemplateResponse(request, "denylist_bulk_set_po_version.html", context)


    def save_model(self, request, obj, form, change):
        obj.full_clean()
        return super().save_model(request, obj, form, change)



@admin.register(Crosswalk)
class CrosswalkAdmin(AdminModelTemplateAdmin):
    """
    Admin interface for the `Crosswalk` model.

    This class manages relationships between modules that can be substituted for one another.
    It uses autocompletion for efficient module selection and optimizes queries.

    Attributes:
        autocomplete_fields (tuple): Enables autocompletion for `from_module` and `to_module`.
        list_display (tuple): Fields to show in the list view.
        search_fields (tuple): Fields to enable searching across both linked modules.
        ordering (tuple): The default sort order.
        list_select_related (tuple): Optimizes database queries for foreign key lookups.
    """

    autocomplete_fields = ("from_module", "to_module")
    list_display = ("from_module", "to_module", "created_at", "updated_at")
    search_fields = (
        "from_module__code",
        "from_module__name_de",
        "from_module__name_en",
        "to_module__code",
        "to_module__name_de",
        "to_module__name_en",
    )
    ordering = ("from_module__code", "to_module__code")
    list_select_related = ("from_module", "to_module")
    formfield_overrides = {
        models.TextField: {
            "widget": WysiwygWidget,
        }
    }
