
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from apps.core.utils.data_picker import default_data_root

DEFAULT_DATA_DIR = default_data_root()


class Command(BaseCommand):
    help = "Export all data (catalog + ruleset, optionally students)."

    def add_arguments(self, parser):
        parser.add_argument(
            "base_dir",
            nargs="?",
            type=str,
            default=None,
            help=f"Base export directory (defaults to {DEFAULT_DATA_DIR}).",
        )
        parser.add_argument(
            "--include-students",
            action="store_true",
            help="Also export student dump (encrypted).",
        )

    def handle(self, *args, **opts):
        base_dir = (
            Path(opts["base_dir"]).resolve()
            if opts.get("base_dir")
            else DEFAULT_DATA_DIR.resolve()
        )

        # Always create dirs (fresh env friendly)
        base_dir.mkdir(parents=True, exist_ok=True)

        # Keep dumps isolated in one place
        dump_dir = base_dir / "dump"
        dump_dir.mkdir(parents=True, exist_ok=True)

        self.stdout.write(self.style.WARNING(f"Export base dir: {base_dir}"))
        self.stdout.write(self.style.WARNING(f"Dump dir: {dump_dir}"))

        # Export catalog + ruleset always
        call_command("export_catalog", str(dump_dir))
        call_command("export_ruleset", str(dump_dir))

        # Students optional (sensitive)
        if opts.get("include_students"):
            call_command("export_student", str(dump_dir))
