from django.db import models
from apps.core.models import TimeStampedModel
from django.utils.translation import gettext_lazy as _

class Program(TimeStampedModel):
    """
    Represents an academic degree program at the university, such as
    'Computer Science' or 'Business Administration'.
    """

    code = models.SlugField(
        max_length=64,
        unique=True,
        verbose_name=_("Code"),
        help_text=_("A unique, URL-friendly code for the program (e.g., 'inf' for Informatics)."),
    )
    name = models.CharField(
        max_length=200,
        verbose_name=_("Name"),
        help_text=_("The full name of the degree program."),
    )

    def __str__(self):
        return f"{self.code} - {self.name}"

    class Meta:
        ordering = ["code"]
        verbose_name = _("Program")
        verbose_name_plural = _("Programs")