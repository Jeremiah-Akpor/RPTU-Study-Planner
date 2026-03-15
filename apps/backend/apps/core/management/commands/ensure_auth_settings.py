from django.conf import settings
from django.core.management.base import BaseCommand

from apps.core.models import AuthSettings


class Command(BaseCommand):
    help = "Ensure a single AuthSettings row exists, seeded from .env/settings."

    def handle(self, *args, **options):
        if AuthSettings.objects.exists():
            self.stdout.write(self.style.SUCCESS("AuthSettings already exists."))
            return

        AuthSettings.objects.create(
            auth_mode=getattr(settings, "AUTH_MODE", "local").lower(),
            student_only_idp=bool(getattr(settings, "AUTH_STUDENT_ONLY_IDP", False)),
        )
        self.stdout.write(
            self.style.SUCCESS("AuthSettings created from settings/.env.")
        )
