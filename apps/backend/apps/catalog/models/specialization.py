from django.db import models
from django.forms import ValidationError
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _
from apps.catalog.models import Module


class Specialization(TimeStampedModel):
    """
    Represents a global specialization/track (e.g., 'Information Systems').
    PO-specific applicability lives in POSpecializationOption.
    """
    program = models.ForeignKey(
        "catalog.Program",
        on_delete=models.CASCADE,
        related_name="specializations",
        verbose_name=_("Program"),
        help_text=_("The study program this specialization belongs to."),
    )
    
    key = models.SlugField(
        max_length=64,
        unique=True,
        verbose_name=_("Key"),
        help_text=_("Global unique key for the specialization."),
    )
    name_de = models.CharField(
        max_length=200,
        verbose_name=_("Name (German)"),
        help_text=_("The name of the specialization in German."),
    )
    name_en = models.CharField(
        max_length=200,
        verbose_name=_("Name (English)"),
        help_text=_("The name of the specialization in English."),
    )
    description_de = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("Description (German)"),
        help_text=_("Description in German."),
    )
    description_en = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("Description (English)"),
        help_text=_("Description in English."),
    )
    specialization_coordinator = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name=_("Specialization coordinator"),
        help_text=_("Name of the specialization coordinator."),
    )
    career_opportunities = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("Career opportunities"),
        help_text=_("Potential career paths related to this specialization."),
    )
    modules = models.ManyToManyField(
        Module,
        through="catalog.SpecModule",
        related_name="specializations_m2m",
        blank=True,
        verbose_name=_("Modules"),
        help_text=_("Modules associated with this specialization."),
    )
    
    

    class Meta:
        ordering = ["key"]
        verbose_name = _("Specialization")
        verbose_name_plural = _("Specializations")
        constraints = [
            models.UniqueConstraint(fields=["program", "key"], name="uq_spec_program_key")
        ]

    def __str__(self):
        return f"{self.key}: {self.name_en} / {self.name_de}"


class AllowedIn(models.TextChoices):
    """
    Defines the academic area a specialization module can count towards.
    """

    VERT = "VERT", _("VERT")
    ERG = "ERG", _("ERG")
    BOTH = "BOTH", _("BOTH")


class SpecKind(models.TextChoices):
    """
    Defines the kind of activity within a specialization.
    """

    LECTURE = "LECTURE", _("LECTURE")
    PROJECT = "PROJECT", _("PROJECT")
    SEMINAR = "SEMINAR", _("SEMINAR")
    OTHER = "OTHER", _("OTHER")


class SpecModule(TimeStampedModel):
    """
    A through model that links a `Module` to a `Specialization`, providing
    additional information about the module's role within that specialization.
    """

    module = models.ForeignKey(
        Module,
        on_delete=models.PROTECT,
        related_name="specialization_links",
        verbose_name=_("Module"),
        help_text=_("The module linked to the specialization."),
    )
    specialization = models.ForeignKey(
        Specialization,
        on_delete=models.CASCADE,
        related_name="specmodule_links",
        verbose_name=_("Specialization"),
        help_text=_("The specialization this module belongs to."),
    )
    allowed_in = models.CharField(
        max_length=4,
        choices=AllowedIn.choices,
        default=AllowedIn.BOTH,
        verbose_name=_("Allowed in"),
        help_text=_("Counts as specialization (VERT), elective (ERG), or both."),
    )
    kind = models.CharField(
        max_length=10,
        choices=SpecKind.choices,
        default=SpecKind.LECTURE,
        verbose_name=_("Kind"),
        help_text=_("The type of activity within the specialization."),
    )
    notes = models.TextField(
        null=True,
        blank=True,
        verbose_name=_("Notes"),
        help_text=_("Additional notes about the module's role in the specialization."),
    )

    class Meta:
        unique_together = ("module", "specialization")
        verbose_name = _("Specialization Module")
        verbose_name_plural = _("Specialization Modules")

    def __str__(self):
        return f"{self.specialization}:{self.module.code}"
    
    


class POSpecializationOption(TimeStampedModel):
    """
    Allowed specialization option for a specific PO version.
    Defines which specializations a student may choose under this PO.
    """

    po_version = models.ForeignKey(
        "catalog.POVersion",
        on_delete=models.CASCADE,
        related_name="specialization_options",
        verbose_name=_("PO Version"),
        help_text=_("The PO version this option belongs to."),
    )
    specialization = models.ForeignKey(
        "catalog.Specialization",
        on_delete=models.PROTECT,
        related_name="options",
        verbose_name=_("Specialization"),
        help_text=_("A specialization allowed under this PO version."),
    )
    def clean(self):
        # Ensure the specialization belongs to the same program as the PO version
        if self.specialization.program_id != self.po_version.program_id:
            raise ValidationError(
                _("Specialization must belong to the same program as the PO version.")
            )

    class Meta:
        ordering = ["po_version__code", "id"]
        verbose_name = _("PO Specialization Requirement")
        verbose_name_plural = _("PO Specialization Requirements")
        constraints = [
            models.UniqueConstraint(
                fields=["po_version", "specialization"],
                name="uniq_po_spec_req_",
            ),
        ]

    def __str__(self):
        return f"{self.po_version.code}:{self.specialization.key}"
