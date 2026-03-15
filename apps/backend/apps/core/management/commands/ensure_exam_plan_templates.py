from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.models import ExamPlanTemplate


class Command(BaseCommand):
    help = "Ensure the default exam plan CSV/HTML templates exist in the database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--data-root",
            default=None,
            help="Base data root (defaults to apps/backend/data).",
        )

    def handle(self, *args, **options):
        data_root = Path(options.get("data_root") or (Path(settings.BASE_DIR) / "data")).resolve()
        csv_path = data_root / "Terms_Conditions" / "exam_plan_template.csv"
        html_path = data_root / "Terms_Conditions" / "exam_plan_template.html"

        if not csv_path.exists() or not html_path.exists():
            raise CommandError(
                f"Missing exam plan templates. Expected {csv_path} and {html_path}."
            )

        csv_content = csv_path.read_text(encoding="utf-8").strip()
        html_content = html_path.read_text(encoding="utf-8").strip()

        tpl = ExamPlanTemplate.objects.filter(key="default").first()
        if tpl and tpl.csv_template.strip() and tpl.html_template.strip():
            self.stdout.write(self.style.SUCCESS("Exam plan templates already present; skipping."))
            return

        ExamPlanTemplate.objects.update_or_create(
            key="default",
            defaults={"csv_template": csv_content, "html_template": html_content},
        )
        self.stdout.write(self.style.SUCCESS("Ensured exam plan templates."))
