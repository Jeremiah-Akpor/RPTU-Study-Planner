from django import forms
import os
from django.db import models
from django.contrib import admin, messages
from unfold.admin import ModelAdmin
from unfold.contrib.import_export.forms import ExportForm, ImportForm
from import_export.admin import ImportExportModelAdmin
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from crispy_forms.helper import FormHelper
from unfold.layout import Submit
from unfold.widgets import (
    UnfoldAdminSelectWidget,
    UnfoldAdminFileFieldWidget,
    UnfoldAdminImageFieldWidget,
)

from .models import AuthSettings, TermsAndConditions, ExamPlanTemplate
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from pathlib import Path
import csv
import io
from base64 import b64encode
from django.utils.html import escape
from django.http import HttpResponse
from django.utils import timezone
from djangocodemirror.widgets import CodeMirrorAdminWidget
from unfold_markdown.widgets import MarkdownWidget

# Register your models here.

class AdminModelTemplateAdmin(ModelAdmin, ImportExportModelAdmin):
    export_form_class = ExportForm
    import_form_class = ImportForm


class SettingsFormHelper(FormHelper):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.template_pack = "unfold_crispy"
        self.form_tag = False
        self.form_id = "settings-form"
        self.add_input(Submit("submit", _("Save")))


class SettingsForm(forms.Form):
    auth_mode = forms.ChoiceField(
        choices=AuthSettings.AuthMode.choices,
        required=True,
        widget=UnfoldAdminSelectWidget(),
    )
    active_terms_version = forms.ChoiceField(
        choices=[],
        required=True,
        widget=UnfoldAdminSelectWidget(),
        help_text=_("Only versions that have both EN and DE content are selectable."),
    )
    exam_plan_csv = forms.CharField(
        required=False,
        help_text=_("CSV template used for exam plan export."),
        widget=CodeMirrorAdminWidget(config_name="csv"),
    )
    exam_plan_html = forms.CharField(
        required=False,
        help_text=_("HTML template used for exam plan export."),
        widget=CodeMirrorAdminWidget(config_name="htmlmixed"),
    )
    exam_plan_logo = forms.FileField(
        required=False,
        help_text=_("Logo image (PNG/JPG/SVG) used in the exam plan export."),
        widget=UnfoldAdminImageFieldWidget(attrs={"accept": "image/*"}),
    )

    def __init__(self, *args, **kwargs):
        terms_version_choices = kwargs.pop("terms_version_choices", [])
        super().__init__(*args, **kwargs)
        self.fields["active_terms_version"].choices = terms_version_choices
        self.helper = SettingsFormHelper()

    def clean_exam_plan_logo(self):
        upload = self.cleaned_data.get("exam_plan_logo")
        if not upload:
            return upload
        ext = os.path.splitext(upload.name.lower())[1]
        allowed = {".png", ".jpg", ".jpeg", ".svg"}
        if ext not in allowed:
            raise forms.ValidationError(_("Only PNG, JPG, or SVG files are allowed."))
        return upload


def _load_exam_plan_templates() -> tuple[str, str]:
    data_root = Path(settings.BASE_DIR) / "data" / "Terms_Conditions"
    csv_path = data_root / "exam_plan_template.csv"
    html_path = data_root / "exam_plan_template.html"
    csv_content = csv_path.read_text(encoding="utf-8") if csv_path.exists() else ""
    html_content = html_path.read_text(encoding="utf-8") if html_path.exists() else ""
    return csv_content, html_content


def _get_exam_plan_templates() -> tuple[str, str]:
    tpl = ExamPlanTemplate.objects.filter(key="default").first()
    if tpl and (tpl.csv_template.strip() or tpl.html_template.strip()):
        return tpl.csv_template, tpl.html_template
    return _load_exam_plan_templates()


def _preview_exam_plan_csv() -> str:
    csv_text, _ = _get_exam_plan_templates()
    if not csv_text.strip():
        return ""
    rows = list(csv.reader(csv_text.splitlines()))
    max_cols = max((len(r) for r in rows), default=0)
    rows = [r + [""] * (max_cols - len(r)) for r in rows]

    def find_row_index(label: str):
        for idx, row in enumerate(rows):
            if row and row[0].strip().startswith(label):
                return idx
        return None

    idx_name = find_row_index("Name, Vorname:")
    if idx_name is not None:
        rows[idx_name][1] = "Muster, Max"
    idx_mat = find_row_index("Matrikelnummer:")
    if idx_mat is not None:
        rows[idx_mat][1] = "123456"
    idx_mail = find_row_index("E-Mail-Adresse:")
    if idx_mail is not None:
        rows[idx_mail][1] = "max.muster@example.edu"

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    return output.getvalue()


def _preview_exam_plan_html() -> str:
    _, html_template = _get_exam_plan_templates()
    if not html_template.strip():
        return ""
    logo_path = Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / "template_logo.png"
    logo_data = ""
    if logo_path.exists():
        logo_data = b64encode(logo_path.read_bytes()).decode("utf-8")
    logo_src = f"data:image/png;base64,{logo_data}" if logo_data else ""
    logo_tag = f'<img class="logo" src="{logo_src}" />' if logo_src else ""

    def render_rows(rows):
        if not rows:
            return ""
        lines = []
        for entry in rows:
            lines.append(
                "<tr>"
                f"<td>{escape(entry['code'])}</td>"
                f"<td>{escape(entry['title'])}</td>"
                f"<td>{escape(entry['ects'])}</td>"
                f"<td>{escape(entry['semester'])}</td>"
                "<td></td>"
                "</tr>"
            )
        return "\n".join(lines)

    spec_rows = [
        {"code": "MATH101", "title": "Mathematics I", "ects": "6", "semester": "1"},
        {"code": "CS102", "title": "Programming", "ects": "6", "semester": "1"},
    ]
    supp_rows = [
        {"code": "ELEC201", "title": "Elective", "ects": "3", "semester": "3"},
    ]

    context = {
        "logo_tag": logo_tag,
        "now_label": escape(timezone.now().strftime("%d.%m.%Y %H:%M")),
        "full_name": "Max Muster",
        "matric": "123456",
        "email": "max.muster@example.edu",
        "spec_rows": render_rows(spec_rows),
        "supp_rows": render_rows(supp_rows),
    }
    return html_template.format_map(context).strip()


@admin.register(AuthSettings)
class AuthSettingsAdmin(ModelAdmin):
    list_display = (
        "auth_mode",
        "updated_at",
    )
    list_filter = ("auth_mode",)
    fieldsets = (
        (
            "Authentication",
            {
                "fields": (
                    "auth_mode",
                )
            },
        ),
    )

    def has_add_permission(self, request):
        return not AuthSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        return redirect("admin:core_authsettings_settings")

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "settings/",
                self.admin_site.admin_view(self.settings_view),
                name="core_authsettings_settings",
            ),
            path(
                "settings/exam-plan.csv",
                self.admin_site.admin_view(self.preview_exam_plan_csv),
                name="core_authsettings_exam_plan_csv",
            ),
            path(
                "settings/exam-plan.html",
                self.admin_site.admin_view(self.preview_exam_plan_html),
                name="core_authsettings_exam_plan_html",
            ),
            path(
                "settings/exam-plan.pdf",
                self.admin_site.admin_view(self.preview_exam_plan_pdf),
                name="core_authsettings_exam_plan_pdf",
            ),
        ]
        return custom + urls

    def settings_view(self, request):
        auth_obj, _ = AuthSettings.objects.get_or_create()
        active_terms = (
            TermsAndConditions.objects.filter(is_active=True)
            .order_by("-updated_at")
            .first()
        )
        initial_version = active_terms.version if active_terms else getattr(
            settings, "TERMS_VERSION", "2026-01-01"
        )

        versions_with_both = TermsAndConditions.objects.exclude(
            content_en=""
        ).exclude(content_de="").order_by("version")
        version_choices = [(t.version, t.version) for t in versions_with_both]
        exam_tpl = ExamPlanTemplate.objects.filter(key="default").first()
        default_csv, default_html = _load_exam_plan_templates()

        if request.method == "POST":
            form = SettingsForm(request.POST, request.FILES, terms_version_choices=version_choices)
            if form.is_valid():
                auth_obj.auth_mode = form.cleaned_data["auth_mode"]
                auth_obj.save(update_fields=["auth_mode"])

                version = form.cleaned_data["active_terms_version"].strip()
                valid_versions = {v for v, _ in version_choices}
                if version not in valid_versions:
                    self.message_user(
                        request,
                        "Selected version must have both EN and DE translations.",
                        level=messages.ERROR,
                    )
                    return redirect("admin:core_authsettings_settings")

                TermsAndConditions.objects.filter(version=version).update(is_active=True)
                TermsAndConditions.objects.exclude(version=version).update(is_active=False)

                csv_template = form.cleaned_data.get("exam_plan_csv") or ""
                html_template = form.cleaned_data.get("exam_plan_html") or ""
                if csv_template.strip() or html_template.strip():
                    ExamPlanTemplate.objects.update_or_create(
                        key="default",
                        defaults={
                            "csv_template": csv_template or (exam_tpl.csv_template if exam_tpl else default_csv),
                            "html_template": html_template or (exam_tpl.html_template if exam_tpl else default_html),
                        },
                    )

                logo_file = form.cleaned_data.get("exam_plan_logo")
                if logo_file:
                    logo_path = Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / "template_logo.png"
                    logo_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(logo_path, "wb") as fh:
                        for chunk in logo_file.chunks():
                            fh.write(chunk)
                    try:
                        from constance import config
                        config.EXAM_PLAN_LOGO = "template_logo.png"
                    except Exception:
                        pass

                self.message_user(request, "Settings saved.", level=messages.SUCCESS)
                return redirect("admin:core_authsettings_settings")
        else:
            if version_choices and initial_version not in {v for v, _ in version_choices}:
                initial_version = version_choices[0][0]
            form = SettingsForm(
                initial={
                    "auth_mode": auth_obj.auth_mode,
                    "active_terms_version": initial_version,
                    "exam_plan_csv": (exam_tpl.csv_template if exam_tpl else default_csv) or "",
                    "exam_plan_html": (exam_tpl.html_template if exam_tpl else default_html) or "",
                },
                terms_version_choices=version_choices,
            )

        context = {
            **self.admin_site.each_context(request),
            "title": "Settings",
            "form": form,
            "preview_csv_url": reverse("admin:core_authsettings_exam_plan_csv"),
            "preview_html_url": reverse("admin:core_authsettings_exam_plan_html"),
            "preview_pdf_url": reverse("admin:core_authsettings_exam_plan_pdf"),
        }
        logo_path = Path(settings.BASE_DIR) / "data" / "Terms_Conditions" / "template_logo.png"
        if logo_path.exists():
            logo_data = b64encode(logo_path.read_bytes()).decode("utf-8")
            context["exam_plan_logo_preview"] = f"data:image/png;base64,{logo_data}"
        return TemplateResponse(request, "admin/settings.html", context)

    def preview_exam_plan_csv(self, request):
        csv_content = _preview_exam_plan_csv()
        response = HttpResponse(csv_content, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="exam_plan_preview.csv"'
        return response

    def preview_exam_plan_html(self, request):
        html = _preview_exam_plan_html()
        response = HttpResponse(html, content_type="text/html")
        response["Content-Disposition"] = 'inline; filename="exam_plan_preview.html"'
        return response

    def preview_exam_plan_pdf(self, request):
        html = _preview_exam_plan_html()
        try:
            from weasyprint import HTML
        except Exception as exc:
            return HttpResponse(f"pdf_renderer_unavailable: {exc}", status=500)
        pdf_bytes = HTML(string=html).write_pdf()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="exam_plan_preview.pdf"'
        return response


@admin.register(TermsAndConditions)
class TermsAndConditionsAdmin(ModelAdmin):
    list_display = ("version", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("version", "content_en", "content_de")
    ordering = ("-is_active", "-version")
    formfield_overrides = {
        models.TextField: {"widget": MarkdownWidget},
    }
    fieldsets = (
        (
            "Terms",
            {
                "fields": (
                    "version",
                    "is_active",
                    "content_en",
                    "content_de",
                )
            },
        ),
    )
