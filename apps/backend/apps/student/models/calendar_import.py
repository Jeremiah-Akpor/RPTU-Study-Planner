from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

from .profile import StudentProfile


class StudentCalendarImport(TimeStampedModel):
    """
    Stores the last uploaded iCal content and derived events for a student.
    """

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="calendar_imports",
    )
    filename = models.CharField(max_length=255, blank=True, default="")
    content_hash = models.CharField(max_length=64, blank=True, default="")
    content = models.TextField(blank=True, default="")
    events = models.JSONField(default=list, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["student", "created_at"]),
        ]

    def __str__(self) -> str:
        label = self.filename or "calendar.ics"
        return f"{self.student_id}: {label}"


__all__ = ["StudentCalendarImport"]
