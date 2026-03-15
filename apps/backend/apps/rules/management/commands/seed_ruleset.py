import os
import subprocess
from pathlib import Path
from typing import List

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.utils.data_picker import default_data_root

DEFAULT_DATA_DIR = default_data_root()
RULESET_DUMP_NAME = "ruleset.dump"


def _db_args() -> List[str]:
    db = settings.DATABASES.get("default", {})
    engine = db.get("ENGINE", "")
    if "postgres" not in engine:
        raise CommandError("pg_restore requires a PostgreSQL database.")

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
    help = "Restore ruleset tables using pg_restore."

    def add_arguments(self, parser):
        parser.add_argument(
            "data_root",
            nargs="?",
            type=str,
            default=None,
            help=f"Base import directory (defaults to {DEFAULT_DATA_DIR}).",
        )
        parser.add_argument("--jobs", type=int, default=4)

    def handle(self, *args, **opts):
        data_root = (
            Path(opts["data_root"]).resolve()
            if opts.get("data_root")
            else DEFAULT_DATA_DIR.resolve()
        )

        if not data_root.exists():
            raise CommandError(f"Base dir does not exist: {data_root}")
        
        jobs = int(opts.get("jobs") or 4)
        if jobs != 1:
            self.stdout.write(
                self.style.WARNING("Parallel jobs are ignored for streamed restores.")
            )
        dump_path = data_root / "dump" / RULESET_DUMP_NAME
        
        if "dump" in data_root.parts:
            dump_path = data_root / RULESET_DUMP_NAME
        if not dump_path.exists():
            raise CommandError(f"Ruleset dump not found: {dump_path}")

        cleanup_sql = (
            "DO $$ DECLARE r RECORD; BEGIN "
            "FOR r IN SELECT tablename FROM pg_tables "
            "WHERE schemaname = 'public' AND tablename LIKE 'rules_%' "
            "LOOP EXECUTE format('DROP TABLE IF EXISTS %I.%I CASCADE', 'public', r.tablename); "
            "END LOOP; END $$;"
        )
        cleanup_cmd = [
            "psql",
            "-v",
            "ON_ERROR_STOP=1",
            "-d",
            _db_name(),
            "-c",
            cleanup_sql,
        ]
        cleanup_cmd.extend(_db_args())

        pg_restore_cmd = [
            "pg_restore",
            "--clean",
            "--if-exists",
            "--no-owner",
            "--no-privileges",
            "--exit-on-error",
            "-f",
            "-",
            str(dump_path),
        ]

        sed_cmd = ["sed", "/^SET transaction_timeout/d"]

        psql_cmd = [
            "psql",
            "-v",
            "ON_ERROR_STOP=1",
            "-d",
            _db_name(),
        ]
        psql_cmd.extend(_db_args())

        self.stdout.write(self.style.WARNING("Restoring ruleset dump..."))
        subprocess.run(cleanup_cmd, check=True, env=_pg_env())
        restore_proc = subprocess.Popen(
            pg_restore_cmd, stdout=subprocess.PIPE, env=_pg_env()
        )
        assert restore_proc.stdout is not None
        sed_proc = subprocess.Popen(sed_cmd, stdin=restore_proc.stdout, stdout=subprocess.PIPE)
        restore_proc.stdout.close()
        assert sed_proc.stdout is not None
        psql_proc = subprocess.Popen(psql_cmd, stdin=sed_proc.stdout, env=_pg_env())
        sed_proc.stdout.close()

        restore_return = restore_proc.wait()
        sed_return = sed_proc.wait()
        psql_return = psql_proc.wait()

        if restore_return != 0:
            raise CommandError("pg_restore failed for ruleset data.")
        if sed_return != 0:
            raise CommandError("sed failed while filtering ruleset restore.")
        if psql_return != 0:
            raise CommandError("psql failed while restoring ruleset data.")

        self.stdout.write(self.style.SUCCESS("Ruleset restore complete"))
