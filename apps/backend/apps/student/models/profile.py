from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.catalog.models import POVersion, Specialization

class OnboardingStatus(models.TextChoices):
    NOT_STARTED = "not_started", _("Not Started")
    IN_PROGRESS = "in_progress", _("In Progress")
    COMPLETED = "completed", _("Completed")
    

class OnboardingProgress(models.TextChoices):
    CHOOSING_PROGRAM = "choosing_program", _("Choosing Program")
    CHOOSING_SPECIALIZATION = "choosing_specialization", _("Choosing Specialization")
    ACCEPT_TERMS = "accept_terms", _("Accept Terms")
    CHOOSING_SPECIALIZATION_MODULES = "choosing_specialization_modules", _("Choosing Specialization Modules")
    CHOOSING_SUPPLEMENTARY_MODULES = "choosing_supplementary_modules", _("Choosing Supplementary Modules")
    DONE = "done", _("Done")


class StudentProfile(TimeStampedModel):
    """
    Student-facing profile (separate from catalog and rules).
    Uses Django User for identity fields (first_name/last_name/email).
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    
    program = models.ForeignKey(
        'catalog.Program',
        on_delete=models.PROTECT,
        related_name="student_profiles",
        null=True,
        blank=True,
    )
    
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    terms_version = models.CharField(max_length=32, blank=True, default="")

    
    onboarding_status = models.CharField(
        max_length=32,
        choices=OnboardingStatus.choices,
        default=OnboardingStatus.NOT_STARTED,
    )
    
    onboarding_progress = models.CharField(
        max_length=32,
        choices=OnboardingProgress.choices,
        default=OnboardingProgress.ACCEPT_TERMS,
    )

    matriculation_number = models.CharField(
        max_length=32,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text=_("University matriculation number (Matrikelnummer)."),
    )

    po_version = models.ForeignKey(
        POVersion,
        on_delete=models.PROTECT,
        related_name="student_profiles",
        null=True,
        blank=True,
    )

    specialization = models.ForeignKey(
        Specialization,
        on_delete=models.PROTECT,
        related_name="student_profiles",
        null=True,
        blank=True,
    )

    starting_semester = models.CharField(
        max_length=16,
        blank=True,
        default="",
        help_text=_("Start semester, e.g. '2025W' or '01.10.2025'."),
    )

    current_semester = models.PositiveSmallIntegerField(
        default=1,
        help_text=_("Current semester number for the student."),
    )

    target_semesters = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        default=6,
        help_text=_("Target number of semesters to complete the program."),
    )
    avg_cp_per_semester = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text=_("Preferred average credit points per semester."),
    )

    earned_credit_points = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text=_("Total earned credit points for the student."),
    )

    class Meta:
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["matriculation_number"]),
        ]

    def clean(self):
        # If both are set, ensure specialization belongs to the same program as the PO version
        if self.po_version_id and self.specialization_id:
            if self.po_version.program_id != self.specialization.program_id:
                raise ValidationError(
                    _("Specialization must belong to the same program as the selected PO version.")
                )
        if self.avg_cp_per_semester is not None and self.avg_cp_per_semester <= 0:
            raise ValidationError(_("Average credit points per semester must be > 0."))

    

    def __str__(self):
        return f"StudentProfile(user={self.user_id}, po={self.po_version_id}, spec={self.specialization_id})"

    def compute_earned_credit_points(self) -> int:
        from .exams_attempt import ExamAttempt

        total = 0
        seen = set()
        attempts = (
            ExamAttempt.objects.filter(student=self, status=ExamAttempt.Status.PASSED)
            .select_related("module", "custom_module")
        )
        for attempt in attempts:
            if attempt.module_id:
                key = ("catalog", attempt.module_id)
                if key in seen:
                    continue
                seen.add(key)
                total += attempt.module.credit_points or 0
            elif attempt.custom_module_id:
                key = ("custom", attempt.custom_module_id)
                if key in seen:
                    continue
                seen.add(key)
                total += attempt.custom_module.credit_points or 0
        return total
