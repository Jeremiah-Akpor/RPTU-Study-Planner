#!/usr/bin/env bash
set -euo pipefail

load_env() {
  if [ -f "$1" ]; then
    set -o allexport
    source "$1"
    set +o allexport
  fi
}

echo "🚀 Starting Career Planner backend setup..."

# --- 🐘 Wait until Postgres accepts connections ---
if [ -n "${POSTGRES_HOST:-}" ]; then
  echo "[WAIT] Waiting for Postgres at $POSTGRES_HOST:${POSTGRES_PORT:-5432}..."
  until python - <<'PY'
import os, psycopg
try:
    psycopg.connect(
        host=os.environ.get("POSTGRES_HOST","db"),
        port=os.environ.get("POSTGRES_PORT","5432"),
        dbname=os.environ.get("POSTGRES_DB","planner"),
        user=os.environ.get("POSTGRES_USER","planner"),
        password=os.environ.get("POSTGRES_PASSWORD","planner"),
    ).close()
    exit(0)
except Exception:
    exit(1)
PY
  do
    sleep 1
  done
  echo "✅ Postgres is ready!"
fi

# --- 🌐 i18n: Clean duplicates & compile ---
echo "🧩 Checking gettext tools..."
if ! command -v msguniq >/dev/null 2>&1 || ! command -v msgattrib >/dev/null 2>&1; then
  echo "ERROR: gettext tools not found (need 'msguniq' and 'msgattrib')."
  echo "TIP: Install them in your image:"
  echo "   Debian/Ubuntu: apt-get update && apt-get install -y gettext"
  echo "   Alpine:        apk add --no-cache gettext"
  exit 1
fi

echo "🧹 Cleaning duplicates in .po files..."
found_any_po="no"
while IFS= read -r -d '' loc; do
  po="$loc/django.po"
  [ -f "$po" ] || continue
  found_any_po="yes"
  echo "   🗂  Processing $po"
  [ -f "$po.bak" ] || cp "$po" "$po.bak" || true
  msgattrib --no-obsolete --clear-fuzzy -o "$po" "$po" || true
  msguniq --use-first -o "$po" "$po" || true
done < <(find . -type d -path "*/locale/*/LC_MESSAGES" -print0)

if [ "$found_any_po" = "no" ]; then
  echo "⚠️  No locale folders with django.po found."
fi

# compile from the directory that has manage.py
if [ -f "manage.py" ]; then
  MANAGE_DIR="."
elif [ -f "apps/backend/manage.py" ]; then
  MANAGE_DIR="apps/backend"
else
  echo "❌ ERROR: manage.py not found in '.' or 'apps/backend' — adjust MANAGE_DIR."
  exit 1
fi

cd "$MANAGE_DIR"
echo "change directory to $PWD"

# Auto-update translations if in dev mode
if [ "${DJANGO_RUN_MODE:-dev}" = "dev" ]; then
  echo "🌍 Running makemessages (auto-discover translations)..."
  if ! (  python manage.py makemessages -a --ignore venv --ignore node_modules ); then
    echo "❌ ERROR: makemessages failed. Please check your translation files."
    exit 1
  fi
else
  echo "⚙️  Skipping makemessages in production mode."
fi

echo "🌍 Compiling translation messages..."
(  python manage.py compilemessages -v 2 ) || {
  echo "⚠️  Some translations failed to compile — continuing anyway."
}
echo "✅ i18n setup done."

# helper: directory missing OR empty
dir_is_empty() {
  [ ! -d "$1" ] || [ -z "$(ls -A "$1" 2>/dev/null)" ]
}

# ----------------------------
# 🧰 Staticfiles restore (only if /app/staticfiles is missing/empty)
# ----------------------------
STATIC_ROOT="${DJANGO_STATIC_ROOT:-/app/staticfiles}"
STATIC_BUNDLE_ROOT="${DJANGO_STATIC_BUNDLE_PATH:-/app/staticfiles_bundle}"

if dir_is_empty "$STATIC_ROOT"; then
  echo "🧰 Staticfiles directory is missing or empty: $STATIC_ROOT"

  if [ -d "$STATIC_BUNDLE_ROOT" ] && [ -n "$(ls -A "$STATIC_BUNDLE_ROOT" 2>/dev/null)" ]; then
    echo "🧰 Restoring staticfiles bundle from $STATIC_BUNDLE_ROOT → $STATIC_ROOT"
    mkdir -p "$STATIC_ROOT"
    cp -a "$STATIC_BUNDLE_ROOT"/. "$STATIC_ROOT"/
  else
    echo "⚠️ Staticfiles bundle is missing or empty at: $STATIC_BUNDLE_ROOT"
    echo "   Proceeding without bundle restore."
  fi
fi

# Ensure static root is writable for collectstatic
mkdir -p "$STATIC_ROOT"
if [ "$(id -u)" -eq 0 ]; then
  chown -R "${APP_UID:-1000}:${APP_GID:-1000}" "$STATIC_ROOT"
fi
chmod -R 755 "$STATIC_ROOT"

# --- 🧱 Run migrations & collectstatic ---
echo "📦 Collecting static files & running migrations..."
export DJANGO_SKIP_DB_AUTH_SETTINGS=1
python manage.py collectstatic --noinput
python manage.py migrate --noinput
echo "✅ Database migrations complete."

# --- 🔐 Ensure AuthSettings singleton ---
echo "🔐 Ensuring AuthSettings row exists..."
python manage.py ensure_auth_settings || true

# --- 📄 Ensure default Terms & Conditions ---
echo "📄 Ensuring default Terms & Conditions exist..."
python manage.py ensure_terms --activate || true

# --- 🧾 Ensure exam plan templates ---
echo "🧾 Ensuring exam plan templates exist..."
python manage.py ensure_exam_plan_templates || true

# --- 🖼️ Copy logos (optional) ---
if [ -d "/app/customfiles" ] && [ -d "/app/staticfiles" ]; then
  echo "🖼️  Copying custom files to static directory..."
  cp -r /app/customfiles/ /app/staticfiles/
fi

# ----------------------------
# 📦 Seed-bundle restore (only if /app/data is missing/empty)
# ----------------------------
DATA_ROOT="${DJANGO_PO_DATA_PATH:-/app/data}"
SEED_BUNDLE_ROOT="${DJANGO_SEED_DATA_PATH:-/app/seed_bundle}"

if dir_is_empty "$DATA_ROOT"; then
  echo "📦 Data directory is missing or empty: $DATA_ROOT"

  if [ -d "$SEED_BUNDLE_ROOT" ] && [ -n "$(ls -A "$SEED_BUNDLE_ROOT" 2>/dev/null)" ]; then
    echo "📦 Restoring seed bundle from $SEED_BUNDLE_ROOT → $DATA_ROOT"
    mkdir -p "$DATA_ROOT"
    cp -a "$SEED_BUNDLE_ROOT"/. "$DATA_ROOT"/
    echo "✅ Seed bundle restored."
  else
    echo "⚠️ Seed bundle is missing or empty at: $SEED_BUNDLE_ROOT"
    echo "   Cannot restore initial data. Aborting."
    exit 1
  fi
fi

# ----------------------------
# ✅ Safeguard: ensure at least one PO exists under data root
# ----------------------------
# We check for any folder matching: data/<PROGRAM>/po/<YEAR>
# HAS_ANY_PO="$(
# python - <<'PY'
# from pathlib import Path
# import os

# data_root = Path(os.environ.get("DJANGO_PO_DATA_PATH", "/app/data")).resolve()
# found = False

# if data_root.exists():
#     for program_dir in data_root.iterdir():
#         if not program_dir.is_dir():
#             continue
#         po_dir = program_dir / "po"
#         if not po_dir.is_dir():
#             continue
#         for year_dir in po_dir.iterdir():
#             if year_dir.is_dir() and year_dir.name.isdigit():
#                 found = True
#                 break
#         if found:
#             break

# print("True" if found else "False")
# PY
# )"

# if [ "$HAS_ANY_PO" != "True" ]; then
#   echo "⚠️ No PO data found under $DATA_ROOT (expected data/<PROGRAM>/po/<YEAR>)."
#   echo "   Check your volume mount or seed bundle contents."
#   exit 1
# fi

# ----------------------------
# 🌱 One-time DB seeding (only if forced OR DB empty)
# ----------------------------
FORCE_SEED="${DJANGO_FORCE_SEED_IMPORT:-no}"

echo "🔎 Checking whether any Programs exist..."
HAS_PROGRAMS="$(
timeout 20s python - <<'PY'
import os, sys, django
print("seed-check: starting", file=sys.stderr, flush=True)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "planner.settings")
django.setup()
print("seed-check: django setup ok", file=sys.stderr, flush=True)
from apps.catalog.models import Program
print("True" if Program.objects.exists() else "False")
PY
)"
if [ $? -eq 124 ]; then
  echo "❌ Seed check timed out after 20s."
  exit 1
fi
echo "🔎 Program check result: $HAS_PROGRAMS"

if [ "$FORCE_SEED" = "yes" ] || [ "$FORCE_SEED" = "True" ] || [ "$HAS_PROGRAMS" != "True" ]; then
  echo "🌱 Seeding database (one-time)..."
  # If your updated seed_data supports "seed everything" when base_dir is passed,
  # this will seed all POs under DATA_ROOT and ignore Terms_Conditions.
  python manage.py seed_data "$DATA_ROOT"
  echo "✅ Data seeding complete."
else
  echo "✅ Data already initialized — skipping seeding."
fi


# --- 👑 Bootstrap initial superuser ---
INIT_USER_FILE="${INIT_USER_FILE:-./secrets/.env.init_user}"
if [ -f "$INIT_USER_FILE" ]; then
  echo "👤 Creating initial superuser from $INIT_USER_FILE"
  # shellcheck disable=SC1090
  . "$INIT_USER_FILE"

  python manage.py createsuperuser \
    --noinput \
    --username "$DJANGO_SUPERUSER_USERNAME" \
    --email "$DJANGO_SUPERUSER_EMAIL" || true

  python manage.py shell -c "
from django.contrib.auth import get_user_model;
User = get_user_model();
u, created = User.objects.get_or_create(username='$DJANGO_SUPERUSER_USERNAME', defaults={'email':'$DJANGO_SUPERUSER_EMAIL'});
if created or not u.check_password('$DJANGO_SUPERUSER_PASSWORD'):
    u.set_password('$DJANGO_SUPERUSER_PASSWORD'); u.save();
" || true

  rm -f "$INIT_USER_FILE"
  echo "✅ Superuser created and init file removed."
else
  echo "⚙️  No init user file found — skipping superuser bootstrap."
fi

# --- 🚀 Start server ---
if [ "${DJANGO_RUN_MODE:-dev}" = "prod" ]; then
  unset DJANGO_SKIP_DB_AUTH_SETTINGS
  export DEBUG=False
  echo "🦄 Starting Gunicorn in production mode..."
  exec gunicorn planner.wsgi:application \
      --bind 0.0.0.0:8000 \
      --workers "${GUNICORN_WORKERS:-3}" \
      --timeout "${GUNICORN_TIMEOUT:-60}" \
      --log-level "${GUNICORN_LOG_LEVEL:-info}"
else
  unset DJANGO_SKIP_DB_AUTH_SETTINGS
  export DEBUG=True
  echo "🧑‍💻 Starting Django development server..."
  exec python manage.py runserver 0.0.0.0:8000
fi
