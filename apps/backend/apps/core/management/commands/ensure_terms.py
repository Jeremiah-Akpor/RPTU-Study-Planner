from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.models import TermsAndConditions
from apps.core.utils.data_picker import default_data_root


class Command(BaseCommand):
    help = "Ensure the default Terms & Conditions version exists in the database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--terms-version",
            default=None,
            help="Terms version to ensure (defaults to settings.TERMS_VERSION).",
        )
        parser.add_argument(
            "--data-root",
            default=None,
            help="Base data root (defaults to apps/backend/data).",
        )
        parser.add_argument(
            "--activate",
            action="store_true",
            help="Mark the ensured version as active.",
        )

    def handle(self, *args, **options):
        version = (options.get("terms_version") or getattr(settings, "TERMS_VERSION", "")).strip()
        if not version:
            raise CommandError("No terms version provided and settings.TERMS_VERSION is empty.")

        data_root = Path(options.get("data_root") or default_data_root()).resolve()
        candidates = [
            data_root / "Terms_Conditions" / version,
            data_root / "terms_conditions" / version,
        ]
        terms_dir = next((p for p in candidates if p.exists() and p.is_dir()), None)
        if not terms_dir:
            raise CommandError(
                f"No terms directory found for version {version}. "
                f"Tried: {', '.join(str(p) for p in candidates)}"
            )

        en_file = terms_dir / "en.md"
        de_file = terms_dir / "de.md"
        if not en_file.exists() or not de_file.exists():
            raise CommandError(
                f"Missing en.md or de.md in {terms_dir} (both are required)."
            )

        content_en = en_file.read_text(encoding="utf-8").strip()
        content_de = de_file.read_text(encoding="utf-8").strip()

        existing = TermsAndConditions.objects.filter(version=version).first()
        if existing and existing.content_en.strip() and existing.content_de.strip():
            self.stdout.write(self.style.SUCCESS("Terms already present; skipping."))
            if options.get("activate"):
                TermsAndConditions.objects.filter(version=version).update(is_active=True)
                TermsAndConditions.objects.exclude(version=version).update(is_active=False)
            return

        obj, created = TermsAndConditions.objects.update_or_create(
            version=version,
            defaults={"content_en": content_en, "content_de": content_de},
        )

        if options.get("activate"):
            TermsAndConditions.objects.filter(version=version).update(is_active=True)
            TermsAndConditions.objects.exclude(version=version).update(is_active=False)

        self.stdout.write(
            self.style.SUCCESS(
                f"Ensured terms {version}: {'created' if created else 'updated'}"
            )
        )
