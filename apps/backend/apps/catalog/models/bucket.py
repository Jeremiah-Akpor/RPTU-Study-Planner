from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _
from .module import Module
from .denylist import DenyList


class Bucket(TimeStampedModel):
    """
    Global bucket definition reusable across PO versions.
    PO-specific placement and hierarchy live on PoBucket.
    """

    program = models.ForeignKey(
        "catalog.Program",
        on_delete=models.CASCADE,
        related_name="buckets",
        verbose_name=_("Program"),
        help_text=_("The study program this bucket belongs to."),
    )

    key = models.SlugField(
        max_length=64,
        verbose_name=_("Key"),
        unique=True,
        help_text=_("Global unique key for the bucket."),
    )
    name_de = models.CharField(
        max_length=200,
        verbose_name=_("Name (German)"),
        help_text=_("The name of the bucket in German."),
    )
    name_en = models.CharField(
        max_length=200,
        verbose_name=_("Name (English)"),
        help_text=_("The name of the bucket in English."),
    )
    description_de = models.TextField(
        blank=True,
        verbose_name=_("Description (German)"),
        help_text=_("Description in German."),
    )
    description_en = models.TextField(
        blank=True,
        verbose_name=_("Description (English)"),
        help_text=_("Description in English."),
    )

    modules = models.ManyToManyField(
        Module,
        through="catalog.ModuleBucket",
        related_name="buckets_module_m2m",
        blank=True,
        verbose_name=_("Modules"),
        help_text=_("Modules associated with this bucket."),
    )

    def __str__(self):
        return self.key

    class Meta:
        ordering = ["key"]
        verbose_name = _("Bucket")
        verbose_name_plural = _("Buckets")
        unique_together = ("program", "key")


class BucketType(models.TextChoices):
    CORE = "CORE", _("Pflicht / Mandatory / Core")
    VERT = "VERT", _("Vertiefung / Specialization ")
    ERG = "ERG", _("Ergänzung / Supplementary / Elective")
    THESIS = "THESIS", _("Abschlussarbeit / Thesis")


class PoBucketPurpose(models.TextChoices):
    CURRICULUM = "CURRICULUM", _("Curriculum")  # normal PO bucket
    SPEC_SELECTION = "SPEC_SELECTION", _(
        "Specialization Selection"
    )  # where chosen specialization modules live
    SUPP_SELECTION = "SUPP_SELECTION", _("Supplementary Selection")


class PoBucket(TimeStampedModel):
    """
    PO-specific placement of a global bucket, including hierarchy and LP requirements.
    """

    po_version = models.ForeignKey(
        "POVersion",
        on_delete=models.CASCADE,
        related_name="po_buckets",
        verbose_name=_("PO Version"),
        help_text=_("The PO version this bucket placement belongs to."),
    )
    bucket = models.ForeignKey(
        Bucket,
        on_delete=models.PROTECT,
        related_name="placements",
        verbose_name=_("Bucket"),
        help_text=_("Global bucket being placed into a PO version."),
    )
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
        verbose_name=_("Parent bucket"),
        help_text=_("PO-specific parent bucket for hierarchy."),
    )
    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name=_("Sort order"),
        help_text=_("Optional ordering hint within the PO bucket tree."),
    )

    bucket_type = models.CharField(
        max_length=6,
        choices=BucketType.choices,
        verbose_name=_("Bucket Type"),
        help_text=_("Type of the bucket within the program structure."),
    )
    purpose = models.CharField(
        max_length=20,
        choices=PoBucketPurpose.choices,
        default=PoBucketPurpose.CURRICULUM,
        verbose_name=_("Purpose"),
        help_text=_("Purpose of this bucket within the PO version."),
    )

    def __str__(self):
        pv_code = self.po_version.code if self.po_version_id else "<?>"
        b_key = self.bucket.key if self.bucket_id else "<?>"
        return f"{pv_code}:{b_key}"

    def clean(self):
        if self.parent and self.parent.po_version_id != self.po_version_id:
            raise ValidationError(
                _("Parent bucket must belong to the same PO version.")
            )

    class Meta:
        unique_together = ("po_version", "bucket")
        ordering = ["po_version__code", "sort_order", "bucket__key"]
        verbose_name = _("PO Bucket")
        verbose_name_plural = _("PO Buckets")

        models.UniqueConstraint(
            fields=["po_version", "purpose"],
            condition=models.Q(purpose__in=["SPEC_SELECTION", "SUPP_SELECTION"]),
            name="uniq_selection_bucket_per_po_purpose",
        )


class ModuleBucket(TimeStampedModel):
    """
    A through model that links a `Module` to a `PoBucket`, defining which modules
    are available within a specific bucket of a PO version.
    """

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="bucket_placements",
        verbose_name=_("Module"),
        help_text=_("The module being placed in the bucket."),
    )
    bucket = models.ForeignKey(
        Bucket,
        on_delete=models.CASCADE,
        related_name="module_links",
        verbose_name=_("Bucket"),
        help_text=_("The bucket where the module is placed."),
    )

    ws_semester = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name=_("Winter Semester"),
        help_text=_(
            "The suggested semester in which the module is typically taken when the start semester of the student is Winter semester. This is based on the Students timetable and not on the Module's own semester offering."
        ),
    )
    ss_semester = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name=_("Summer Semester"),
        help_text=_(
            "The suggested semester in which the module is typically taken when the start semester of the student is Summer semester. This is based on the Students timetable and not on the Module's own semester offering."
        ),
    )

    def clean(self):
        # Ensure that the module is not already denied in the program of the bucket
        denylist_qs = DenyList.objects.filter(
            denied_module=self.module, program=self.bucket.program
        )
        if denylist_qs.exists():
            raise ValidationError(
                _("This module is denied for the program associated with the bucket.")
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    class Meta:
        unique_together = ("module", "bucket")
        verbose_name = _("Module Bucket")
        verbose_name_plural = _("Module Buckets")
        constraints = [
            models.UniqueConstraint(
                fields=["module", "bucket"],
                name="uniq_module_bucket_pair",
            ),
        ]
