from django.db import models
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """
    An abstract base class model that provides self-updating `created_at` and
    `updated_at` fields.
    """

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Created at"),
        help_text=_("The date and time when this object was created."),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Updated at"),
        help_text=_("The date and time when this object was last updated."),
    )

    class Meta:
        abstract = True
        verbose_name = _("Timestamped Model")
        verbose_name_plural = _("Timestamped Models")


class AuthSettings(TimeStampedModel):
    class AuthMode(models.TextChoices):
        LOCAL = "local", _("Local")
        OIDC = "oidc", _("OIDC")

    auth_mode = models.CharField(
        max_length=16,
        choices=AuthMode.choices,
        default=AuthMode.LOCAL,
        verbose_name=_("Authentication mode"),
        help_text=_("Select the authentication mode for the platform."),
    )
    student_only_idp = models.BooleanField(
        default=False,
        verbose_name=_("Student IDP only"),
        help_text=_("Disable password login for students when OIDC is enabled."),
    )

    class Meta:
        verbose_name = _("Auth Settings")
        verbose_name_plural = _("Auth Settings")

    def __str__(self) -> str:
        return str(_("Authentication settings"))


class TermsAndConditions(TimeStampedModel):
    version = models.CharField(
        max_length=32,
        verbose_name=_("Version"),
        help_text=_("Version string, e.g. 2026-01-01."),
    )
    content_en = models.TextField(
        verbose_name=_("Content (EN)"),
        help_text=_("Terms and conditions content in English (Markdown)."),
        default=" Terms and Conditions content goes here.",
    )
    content_de = models.TextField(
        verbose_name=_("Content (DE)"),
        help_text=_("Terms and conditions content in German (Markdown)."),
        default="Hier steht der Inhalt der Allgemeinen Geschäftsbedingungen.",
    )
    is_active = models.BooleanField(
        default=False,
        verbose_name=_("Active"),
        help_text=_("Marks the currently active terms version."),
    )

    class Meta:
        verbose_name = _("Terms and Conditions")
        verbose_name_plural = _("Terms and Conditions")
        constraints = [
            models.UniqueConstraint(
                fields=["version"],
                name="uniq_terms_version",
            )
        ]

    def __str__(self) -> str:
        return self.version


class ExamPlanTemplate(TimeStampedModel):
    key = models.CharField(
        max_length=32,
        unique=True,
        default="default",
        verbose_name=_("Key"),
        help_text=_("Singleton key for the exam plan template."),
    )
    csv_template = models.TextField(
        verbose_name=_("CSV Template"),
        help_text=_("CSV template content used for exam plan export."),
    )
    html_template = models.TextField(
        verbose_name=_("HTML Template"),
        help_text=_("HTML template content used for exam plan export."),
    )

    class Meta:
        verbose_name = _("Exam Plan Template")
        verbose_name_plural = _("Exam Plan Templates")

    def __str__(self) -> str:
        return self.key
