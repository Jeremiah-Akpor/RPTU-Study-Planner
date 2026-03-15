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

STUDENT_TABLE_PATTERNS = [
  "public.auth_*",
  "public.account_*",
  "public.socialaccount_*",
  "public.student_*",
  "public.django_content_type",
  "public.django_admin_log",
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
        return keys_dir, gpg_home, public_key, private_key

    if has_public or has_private:
        raise CommandError("Incomplete keypair. Remove existing key(s) to regenerate a matching pair.")

    key_id = _generate_keypair(gpg_home)
    _export_keys(gpg_home, key_id, public_key, private_key)
    return keys_dir, gpg_home, public_key, private_key


class Command(BaseCommand):
    help = "Export student data using pg_dump and encrypt it with GPG."

    def add_arguments(self, parser):
        parser.add_argument(
            "dump_dir",
            nargs="?",
            type=str,
            default=None,
            help=f"Dump directory (defaults to {DEFAULT_DATA_DIR}/dump).",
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

        _, gpg_home, public_key, _ = _ensure_keys(base_dir)

        dump_path = dump_dir / "dump" / STUDENT_DUMP_NAME
        if "dump" in dump_dir.parts:
            dump_path = dump_dir / STUDENT_DUMP_NAME

        pg_dump_cmd = [
            "pg_dump",
            "--format=custom",
            "--no-owner",
            "--no-privileges",
            "--compress=9",
        ]
        for pattern in STUDENT_TABLE_PATTERNS:
            pg_dump_cmd.extend(["--table", pattern])
        pg_dump_cmd.extend(_db_args())
        pg_dump_cmd.append(_db_name())

        gpg_cmd = [
            "gpg",
            "--batch",
            "--yes",
            "--homedir",
            str(gpg_home),
            "--trust-model",
            "always",
            "--encrypt",
            "--recipient-file",
            str(public_key),
            "--output",
            str(dump_path),
        ]

        self.stdout.write(self.style.WARNING("Exporting encrypted student dump..."))

        pg_proc = subprocess.Popen(pg_dump_cmd, stdout=subprocess.PIPE, env=_pg_env())
        gpg_proc = subprocess.Popen(gpg_cmd, stdin=pg_proc.stdout)
        assert pg_proc.stdout is not None
        pg_proc.stdout.close()

        pg_return = pg_proc.wait()
        gpg_return = gpg_proc.wait()

        if pg_return != 0:
            raise CommandError("pg_dump failed for student data.")
        if gpg_return != 0:
            raise CommandError("gpg encryption failed for student data.")

        self.stdout.write(self.style.SUCCESS(f"Wrote {dump_path}"))
