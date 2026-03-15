
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.core.utils.data_picker import default_data_root

DEFAULT_DATA_DIR = default_data_root()


class Command(BaseCommand):
    help = "Seed all data (catalog + ruleset, optionally students) from dumps."

    def add_arguments(self, parser):
        parser.add_argument(
            "base_dir",
            nargs="?",
            type=str,
            default=None,
            help=f"Base import directory (defaults to {DEFAULT_DATA_DIR}).",
        )
        parser.add_argument(
            "--include-students",
            action="store_true",
            help="Also restore student dump (encrypted).",
        )
        parser.add_argument(
            "--jobs",
            type=int,
            default=4,
            help="Parallel jobs for pg_restore (large dataset speedup).",
        )

    def handle(self, *args, **opts):
        base_dir = (
            Path(opts["base_dir"]).resolve()
            if opts.get("base_dir")
            else DEFAULT_DATA_DIR.resolve()
        )

        # Always create dirs (fresh env friendly)
        base_dir.mkdir(parents=True, exist_ok=True)

        dump_dir = base_dir / "dump"
        dump_dir.mkdir(parents=True, exist_ok=True)

        jobs = int(opts.get("jobs") or 4)

        self.stdout.write(self.style.WARNING(f"Import base dir: {base_dir}"))
        self.stdout.write(self.style.WARNING(f"Dump dir: {dump_dir}"))
        self.stdout.write(self.style.WARNING(f"pg_restore jobs: {jobs}"))

        # Restore catalog + ruleset always
        call_command("seed_catalog", str(dump_dir), jobs=jobs)
        call_command("seed_ruleset", str(dump_dir), jobs=jobs)

        # Students optional (sensitive)
        if opts.get("include_students"):
            call_command("seed_student", str(dump_dir), jobs=jobs)
