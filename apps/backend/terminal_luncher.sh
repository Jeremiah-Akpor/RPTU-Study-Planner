#!/usr/bin/env sh
set -e

export DJANGO_PO_DATA_PATH="$PWD/apps/backend/data"
export DJANGO_SEED_DATA_PATH="$PWD/apps/backend/seed_bundle"
export DJANGO_STATIC_ROOT="$PWD/apps/backend/staticfiles"
export DJANGO_STATIC_BUNDLE_PATH="$PWD/apps/backend/staticfiles_bundle"

./apps/backend/entrypoint.sh

