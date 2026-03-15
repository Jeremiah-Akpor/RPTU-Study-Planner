from django.db import models
from django.core.validators import MinValueValidator
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _


class ModuleArea(models.TextChoices):
    """
    Defines the academic area a module belongs to, based on the PO.
    """
    CORE = "CORE", _("CORE")
    VERT = "VERT", _("VERT")
    ERG = "ERG", _("ERG")
    THESIS = "THESIS", _("THESIS")


class ModuleType(models.TextChoices):
    """
    Defines the type of a module (e.g., lecture, project).
    """
    VORLESUNG = "VORLESUNG", _("VORLESUNG")
    PROJEKT = "PROJEKT", _("PROJEKT")
    SEMINAR = "SEMINAR", _("SEMINAR")
    THESIS = "THESIS", _("THESIS")
    PRAKTIKUM = "PRAKTIKUM", _("PRAKTIKUM")
    SONSTIGES = "SONSTIGES", _("SONSTIGES")


class ModuleStatus(models.TextChoices):
    """
    Defines the availability status of a module.
    """
    ACTIVE = "active", _("active")
    DEPRECATED = "deprecated", _("deprecated")
    HIDDEN = "hidden", _("hidden")


class ExamMode(models.TextChoices):
    """
    Defines the type of examination for a module.
    """
    WRITTEN = "WRITTEN", _("WRITTEN")
    ORAL = "ORAL", _("ORAL")
    PRESENTATION = "PRESENTATION", _("PRESENTATION")
    REPORT = "REPORT", _("REPORT")
    PRACTICAL = "PRACTICAL", _("PRACTICAL")
    OTHER = "OTHER", _("OTHER")
    NONE = "NONE", _("NONE")
    # WRITTEN_ORAL = "WRITTEN/ORAL", _("WRITTEN/ORAL")
    PORTFOLIO = "PORTFOLIO", _("PORTFOLIO")


class Workload(models.TextChoices):
    """
    Defines the workload of a module in hours per week. V=Vorlesung (lecture), U=Übung (tutorial), L=Labor (lab).
    """
    v2_1u = "2V+1U", _("2V+1U")
    v3_2u = "3V+2U", _("3V+2U")
    v4_2u = "4V+2U", _("4V+2U")
    l2 = "2L", _("2L")
    v4_4u = "4V+4U", _("4V+4U")
    v2_u2 = "2V+2U", _("2V+2U")
    v2 = "2V", _("2V")
    l4 = "4L", _("4L")
    v3_1u = "3V+1U", _("3V+1U")
    v3_3u = "3V+3U", _("3V+3U")




class Module(TimeStampedModel):
    """
    Represents a single academic module (e.g., a course like 'Introduction to Databases').
    """

    code = models.CharField(
        max_length=64,
        unique=True,
        verbose_name=_("Code"),
        help_text=_("Unique module code (e.g., 'INF-101')."),
    )  # INF-xx...
    name_de = models.CharField(
        max_length=255,
        verbose_name=_("Name (German)"),
        help_text=_("The module name in German."),
    )
    name_en = models.CharField(
        max_length=255,
        verbose_name=_("Name (English)"),
        help_text=_("The module name in English."),
    )
    credit_points = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name=_("Credit points (ECTS)"),
        help_text=_("ECTS credits awarded for completing the module."),
    )
    area = models.CharField(
        max_length=8,
        choices=ModuleArea.choices,
        verbose_name=_("Area"),
        help_text=_("The academic area this module belongs to."),
    )
    type = models.CharField(
        max_length=12,
        choices=ModuleType.choices,
        verbose_name=_("Type"),
        help_text=_("The type of academic activity (e.g., lecture, project)."),
    )
    status = models.CharField(
        max_length=12,
        choices=ModuleStatus.choices,
        default=ModuleStatus.ACTIVE,
        verbose_name=_("Status"),
        help_text=_("The availability status of the module."),
    )
    active_from = models.DateField(
        null=True,
        blank=True,
        default="2018-01-01",
        verbose_name=_("Active from"),
        help_text=_("Date from which the module is offered."),
    )
    active_to = models.DateField(
        null=True,
        blank=True,
        verbose_name=_("Active to"),
        help_text=_("Date until which the module is offered."),
    )
    offered_in = models.CharField(
        max_length=5,
        choices=[("WS", _("Winter semester")), ("SS", _("Summer semester")), ("WS/SS", _("Winter/Summer semester"))],
        default="WS/SS",
        verbose_name=_("Offered in"),
        help_text=_("The semester(s) in which the module is offered."),
    )
    language = models.CharField(
        max_length=20,
        choices=[("DE", _("German")), ("EN", _("English")), ("DE/EN", _("German/English"))],
        default="DE",
        verbose_name=_("Language"),
        help_text=_("Language of instruction."),
    )
    url = models.URLField(
        null=True,
        blank=True,
        verbose_name=_("URL"),
        help_text=_("Link to the module description on the university website."),
    )
    exams_mode = models.CharField(
        max_length=20,
        choices=ExamMode.choices,
        default=ExamMode.WRITTEN,
        verbose_name=_("Examination mode"),
        help_text=_("The primary examination mode for this module."),
    )
    workload = models.CharField(
        max_length=10,
        choices=Workload.choices,
        default=Workload.v2_1u,
        verbose_name=_("Workload"),
        help_text=_("Workload in hours per week (e.g., '2V+1U')."),
    )

    def __str__(self):
        return f"{self.code} {self.name_de} ({self.credit_points} LP)"

    class Meta:
        ordering = ["code"]
        verbose_name = _("Module")
        verbose_name_plural = _("Modules")
        constraints = [
            models.CheckConstraint(
                name="module_dates_chk",
                condition=models.Q(active_to__isnull=True) | models.Q(active_from__lte=models.F("active_to")),
            ),
        ]
