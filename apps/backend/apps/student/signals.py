from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.student.models import StudentProfile
from apps.student.models.exams_attempt import ExamAttempt


@receiver([post_save, post_delete], sender=ExamAttempt)
def sync_earned_credit_points(sender, instance: ExamAttempt, **kwargs):
    profile_id = instance.student_id
    if not profile_id:
        return
    profile = StudentProfile.objects.filter(id=profile_id).first()
    if not profile:
        return
    earned = profile.compute_earned_credit_points()
    StudentProfile.objects.filter(id=profile_id).update(
        earned_credit_points=earned
    )
