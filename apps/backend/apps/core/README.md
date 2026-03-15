# Core App

## Language

- English (default): [README.md](README.md)
- Deutsch: [README.de.md](README.de.md)

The `core` app provides shared foundations for the backend, including:

- Common base models
- Authentication mode/settings state
- Terms and conditions storage
- Exam plan template storage
- Reusable API schema/pagination helpers
- Cross-app domain lookup helpers used by rules and student flows
- Admin settings UI and operational management commands

## Location

- App path: `apps/backend/apps/core`
- Django app config: `apps.core` (`apps/backend/apps/core/apps.py`)

## Core Models

- `TimeStampedModel` (abstract): shared `created_at` / `updated_at` fields
- `AuthSettings`: global auth mode (`local` or `oidc`) and `student_only_idp` toggle
- `TermsAndConditions`: versioned EN/DE markdown terms with `is_active`
- `ExamPlanTemplate`: persisted CSV/HTML templates used for exam plan export

Model definitions live in `apps/backend/apps/core/models.py`.

## Admin Responsibilities

Admin registration and settings workflow live in `apps/backend/apps/core/admin.py`.

Key capabilities:

- Central settings screen via `AuthSettingsAdmin.settings_view`
- Select authentication mode
- Select active terms version (requires both EN and DE content)
- Edit exam plan CSV/HTML templates
- Upload exam plan logo
- Preview/download exam plan as CSV, HTML, and PDF

## Reusable Shared Modules

### `schemas.py`

Shared API schemas used across catalog endpoints:

- `FilterSchema`: base pagination/filter input
- `ListMeta`: paginated response metadata wrapper

File: `apps/backend/apps/core/schemas.py`

### `utils/`

- `auth_settings.py`: runtime getters for auth mode and OIDC settings with safe DB fallback
- `pagination.py`: queryset pagination helper (`_paginate`)
- `data_picker.py`: default data root resolution + interactive/non-interactive directory selection helpers

Files:

- `apps/backend/apps/core/utils/auth_settings.py`
- `apps/backend/apps/core/utils/pagination.py`
- `apps/backend/apps/core/utils/data_picker.py`

### `methods/`

Cross-app lookup helpers consumed by `student`, `rules`, and `rules.services`:

- Active PO lookup: `_get_active_po_version`
- Active ruleset lookup: `_get_active_ruleset`
- Module and bucket lookup: `get_module_by_code`, `get_module_bucket`, `get_parent_bucket`
- Custom module lookup: `get_custom_module_by_code`

Files in `apps/backend/apps/core/methods/`.

## Management Commands

Commands live in `apps/backend/apps/core/management/commands/`.

- `ensure_auth_settings`: create initial `AuthSettings` from Django settings/.env
- `ensure_terms`: ensure a terms version exists from markdown files (optional `--activate`)
- `load_terms`: import/update terms markdown into DB (optional `--activate`)
- `ensure_exam_plan_templates`: seed default exam plan CSV/HTML templates into DB
- `seed_data`: orchestrates restore of catalog/ruleset (and optionally student) dumps
- `export_data`: orchestrates export of catalog/ruleset (and optionally student) dumps

Example usage:

```bash
python manage.py ensure_auth_settings
python manage.py ensure_terms --activate
python manage.py ensure_exam_plan_templates
python manage.py seed_data
python manage.py export_data
```

## Template Tags

Core template tags under `apps/backend/apps/core/templatetags/`:

- `language_switch.py`: computes language switch redirect paths
- `navutils.py`: active navigation helper tags (`is_active_path`, `has_active_path`)

## Testing Status

- Current test file: `apps/backend/apps/core/tests.py` (placeholder)
- Recommended additions:
  - model constraint tests (`TermsAndConditions`, `AuthSettings`)
  - command tests for `ensure_*` and terms import flows
  - admin settings view and template preview tests
