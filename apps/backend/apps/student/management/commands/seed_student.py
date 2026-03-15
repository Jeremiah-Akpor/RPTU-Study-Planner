import os
import subprocess
from pathlib import Path
from typing import List, Tuple

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.utils.data_picker import default_data_root

DEFAULT_DATA_DIR = default_data_root()

STUDENT_DUMP_NAME = "students.dump.gpg"

KEYS_DIRNAME = "keys"
PUBLIC_KEY_NAME = "student_public.key"
PRIVATE_KEY_NAME = "student_private.key"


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


def _keys_paths(base_dir: Path) -> Tuple[Path, Path, Path]:
    keys_dir = base_dir / KEYS_DIRNAME
    public_key = keys_dir / PUBLIC_KEY_NAME
    private_key = keys_dir / PRIVATE_KEY_NAME
    return keys_dir, public_key, private_key


def _gpg_home(keys_dir: Path) -> Path:
    return keys_dir / ".gnupg"


def _ensure_permissions(path: Path, mode: int, label: str) -> None:
    try:
        os.chmod(path, mode)
    except PermissionError as exc:
        raise CommandError(f"Unable to set permissions on {label}: {path}") from exc


def _run_gpg(cmd: List[str], *, gpg_home: Path) -> None:
    env = os.environ.copy()
    env["GNUPGHOME"] = str(gpg_home)
    if env.get("GPG_TTY"):
        env["GPG_TTY"] = env["GPG_TTY"]
    subprocess.run(cmd, check=True, env=env)


def _ensure_gpg_agent(gpg_home: Path) -> None:
    try:
        subprocess.run(
            ["gpgconf", "--homedir", str(gpg_home), "--launch", "gpg-agent"],
            check=True,
        )
    except FileNotFoundError as exc:
        raise CommandError("gpgconf not found. Install gnupg/gpg-agent.") from exc
    except subprocess.CalledProcessError as exc:
        raise CommandError("Failed to launch gpg-agent.") from exc


def _ensure_gpg_agent(gpg_home: Path) -> None:
    try:
        subprocess.run(
            ["gpgconf", "--homedir", str(gpg_home), "--launch", "gpg-agent"],
            check=True,
        )
    except FileNotFoundError as exc:
        raise CommandError("gpgconf not found. Install gnupg/gpg-agent.") from exc
    except subprocess.CalledProcessError as exc:
        raise CommandError("Failed to launch gpg-agent.") from exc


def _export_keys(gpg_home: Path, key_id: str, public_key: Path, private_key: Path) -> None:
    cmd_base = ["gpg", "--batch", "--yes", "--homedir", str(gpg_home)]
    _run_gpg(
        cmd_base + ["--armor", "--export", "-o", str(public_key), key_id],
        gpg_home=gpg_home,
    )
    _run_gpg(
        cmd_base + ["--export-secret-keys", "-o", str(private_key), key_id],
        gpg_home=gpg_home,
    )
    _ensure_permissions(private_key, 0o600, "student private key")
    _ensure_permissions(public_key, 0o644, "student public key")
    if public_key.stat().st_size == 0:
        raise CommandError(f"Public key export failed: {public_key}")


def _generate_keypair(gpg_home: Path) -> str:
    key_id = "student-backup <students@backup.local>"
    cmd = [
        "gpg",
        "--batch",
        "--yes",
        "--homedir",
        str(gpg_home),
        "--pinentry-mode",
        "loopback",
        "--passphrase",
        "",
        "--quick-generate-key",
        key_id,
        "rsa4096",
        "encrypt",
        "never",
    ]
    _run_gpg(cmd, gpg_home=gpg_home)
    return key_id


def _import_private_key(gpg_home: Path, private_key: Path) -> None:
    cmd_base = ["gpg", "--batch", "--yes", "--homedir", str(gpg_home)]
    _run_gpg(cmd_base + ["--import", str(private_key)], gpg_home=gpg_home)


def _prepare_gpg_home(gpg_home: Path) -> None:
    (gpg_home / "private-keys-v1.d").mkdir(parents=True, exist_ok=True)
    (gpg_home / "openpgp-revocs.d").mkdir(parents=True, exist_ok=True)
    _ensure_permissions(gpg_home / "private-keys-v1.d", 0o700, "gpg private keys dir")
    _ensure_permissions(gpg_home / "openpgp-revocs.d", 0o700, "gpg revocation dir")


def _ensure_keys(base_dir: Path) -> Tuple[Path, Path, Path, Path]:
    keys_dir, public_key, private_key = _keys_paths(base_dir)
    keys_dir.mkdir(parents=True, exist_ok=True)
    _ensure_permissions(keys_dir, 0o700, "keys directory")

    gpg_home = _gpg_home(keys_dir)
    gpg_home.mkdir(parents=True, exist_ok=True)
    _ensure_permissions(gpg_home, 0o700, "gpg home")
    _prepare_gpg_home(gpg_home)
    _ensure_gpg_agent(gpg_home)
    _ensure_gpg_agent(gpg_home)

    has_public = public_key.exists()
    has_private = private_key.exists()

    if has_public and has_private:
        _ensure_permissions(public_key, 0o644, "student public key")
        _ensure_permissions(private_key, 0o600, "student private key")
        _import_private_key(gpg_home, private_key)
        return keys_dir, gpg_home, public_key, private_key

    if has_public or has_private:
        raise CommandError("Incomplete keypair. Remove existing key(s) to regenerate a matching pair.")

    key_id = _generate_keypair(gpg_home)
    _export_keys(gpg_home, key_id, public_key, private_key)
    _import_private_key(gpg_home, private_key)
    return keys_dir, gpg_home, public_key, private_key


class Command(BaseCommand):
    help = "Restore student data from an encrypted pg_dump using GPG."

    def add_arguments(self, parser):
        parser.add_argument(
            "dump_dir",
            nargs="?",
            type=str,
            default=None,
            help=f"Dump directory (defaults to {DEFAULT_DATA_DIR}/dump).",
        )
        parser.add_argument(
            "--jobs",
            type=int,
            default=4,
            help="Parallel jobs for pg_restore (large dataset speedup).",
        )

    def handle(self, *args, **opts):
        dump_dir = (
            Path(opts["dump_dir"]).resolve()
            if opts.get("dump_dir")
            else (DEFAULT_DATA_DIR / "dump").resolve()
        )
        base_dir = dump_dir.parent

        base_dir.mkdir(parents=True, exist_ok=True)
        dump_dir.mkdir(parents=True, exist_ok=True)

        _, gpg_home, _, _ = _ensure_keys(base_dir)

        dump_path = dump_dir / STUDENT_DUMP_NAME
        if not dump_path.exists():
            raise CommandError(f"Student dump not found: {dump_path}")

        jobs = int(opts.get("jobs") or 4)
        if jobs != 1:
            self.stdout.write(
                self.style.WARNING("Parallel jobs are ignored for streamed restores.")
            )

        cleanup_sql = (
            "DO $$ DECLARE r RECORD; BEGIN "
            "FOR r IN SELECT tablename FROM pg_tables "
            "WHERE schemaname = 'public' AND ("
            "tablename LIKE 'student_%' OR "
            "tablename LIKE 'auth_%' OR "
            "tablename LIKE 'account_%' OR "
            "tablename LIKE 'socialaccount_%' OR "
            "tablename IN ('django_content_type', 'django_admin_log')"
            ") "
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

        gpg_cmd = [
            "gpg",
            "--batch",
            "--yes",
            "--homedir",
            str(gpg_home),
            "--decrypt",
            str(dump_path),
        ]

        pg_restore_cmd = [
            "pg_restore",
            "--clean",
            "--if-exists",
            "--no-owner",
            "--no-privileges",
            "--exit-on-error",
            "-f",
            "-",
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

        self.stdout.write(self.style.WARNING("Restoring student dump..."))
        subprocess.run(cleanup_cmd, check=True, env=_pg_env())
        gpg_proc = subprocess.Popen(gpg_cmd, stdout=subprocess.PIPE)
        assert gpg_proc.stdout is not None
        restore_proc = subprocess.Popen(
            pg_restore_cmd, stdin=gpg_proc.stdout, stdout=subprocess.PIPE, env=_pg_env()
        )
        gpg_proc.stdout.close()
        assert restore_proc.stdout is not None
        sed_proc = subprocess.Popen(sed_cmd, stdin=restore_proc.stdout, stdout=subprocess.PIPE)
        restore_proc.stdout.close()
        assert sed_proc.stdout is not None
        psql_proc = subprocess.Popen(psql_cmd, stdin=sed_proc.stdout, env=_pg_env())
        sed_proc.stdout.close()

        gpg_return = gpg_proc.wait()
        restore_return = restore_proc.wait()
        sed_return = sed_proc.wait()
        psql_return = psql_proc.wait()

        if gpg_return != 0:
            raise CommandError("gpg decryption failed for student data.")
        if restore_return != 0:
            raise CommandError("pg_restore failed for student data.")
        if sed_return != 0:
            raise CommandError("sed failed while filtering student restore.")
        if psql_return != 0:
            raise CommandError("psql failed while restoring student data.")

        self.stdout.write(self.style.SUCCESS("Student restore complete"))
