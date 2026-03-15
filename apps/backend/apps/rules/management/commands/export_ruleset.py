import os
import subprocess
from pathlib import Path
from typing import List

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.utils.data_picker import default_data_root

DEFAULT_DATA_DIR = default_data_root()
RULESET_DUMP_NAME = "ruleset.dump"
RULESET_TABLE_PATTERNS = [
    "public.rules_*",
]


def _db_args() -> List[str]:
    db = settings.DATABASES.get("default", {})
    engine = db.get("ENGINE", "")
    if "postgres" not in engine:
        raise CommandError("pg_dump requires a PostgreSQL database.")

    args: List[str] = []
    host = db.get("HOST")
    port = db.get("PORT")
    user = db.get("USER")
    if host:
        args.extend(["-h", str(host)])
    if port:
        args.extend(["-p", str(port)])
    if user:
        args.extend(["-U", str(user)])
    return args


def _db_name() -> str:
    name = settings.DATABASES.get("default", {}).get("NAME")
    if not name:
        raise CommandError("DATABASES['default']['NAME'] is required.")
    return str(name)


def _pg_env() -> dict:
    env = os.environ.copy()
    password = settings.DATABASES.get("default", {}).get("PASSWORD")
    if password:
        env["PGPASSWORD"] = str(password)
    return env


class Command(BaseCommand):
    help = "Export ruleset tables using pg_dump -Fc."

    def add_arguments(self, parser):
        parser.add_argument(
            "data_root",
            nargs="?",
            type=str,
            default=None,
            help=f"Base export directory (defaults to {DEFAULT_DATA_DIR}).",
        )

    def handle(self, *args, **opts):
        data_root = (
            Path(opts["data_root"]).resolve()
            if opts.get("data_root")
            else DEFAULT_DATA_DIR.resolve()
        )

        if not data_root.exists():
            raise CommandError(f"Base dir does not exist: {data_root}")

        dump_path = data_root / "dump" / RULESET_DUMP_NAME
        
        if "dump" in data_root.parts:
            dump_path = data_root / RULESET_DUMP_NAME
            

        cmd = [
            "pg_dump",
            "--format=custom",
            "--no-owner",
            "--no-privileges",
            "--compress=9",
        ]
        for pattern in RULESET_TABLE_PATTERNS:
            cmd.extend(["--table", pattern])
        cmd.extend(["--file", str(dump_path)])
        cmd.extend(_db_args())
        cmd.append(_db_name())

        self.stdout.write(self.style.WARNING("Exporting ruleset dump..."))
        subprocess.run(cmd, check=True, env=_pg_env())
        self.stdout.write(self.style.SUCCESS(f"Wrote {dump_path}"))
