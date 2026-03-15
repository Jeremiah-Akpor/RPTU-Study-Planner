# Catalog App

## Language

- English (default): [README.md](README.md)
- Deutsch: [README.de.md](README.de.md)

The `catalog` app is the academic catalog backbone for the backend. It stores and serves:

- Programs
- PO versions (exam regulation versions)
- Buckets and PO-specific bucket placements
- Modules and module-to-bucket mappings
- Specializations and specialization-module mappings
- Denylist rules and module crosswalks

## Location

- App path: `apps/backend/apps/catalog`
- Django app label: `catalog`
- App config: `apps.catalog` (`apps/backend/apps/catalog/apps.py`)

## Core Domain Models

- `Program`: degree programs (`code`, `name`)
- `POVersion`: versioned exam regulations per program (`year`, `status`, effective dates)
- `Bucket`: global curricular buckets per program
- `PoBucket`: PO-specific placement/tree of buckets (`bucket_type`, `purpose`, `parent`)
- `Module`: module catalog entries (credits, type, status, offered semester, language, workload)
- `ModuleBucket`: links modules to buckets with recommended `ws_semester` / `ss_semester`
- `Specialization`: global specialization tracks per program
- `SpecModule`: links modules to specializations
- `POSpecializationOption`: allowed specializations for a given PO version
- `DenyList`: excluded modules at program scope or PO-specific scope
- `Crosswalk`: module substitution/equivalence rules (global or PO-specific)

## API Surface (Ninja)

Catalog routers are mounted in `apps/backend/apps/api/views.py` under `/api/catalog/...`:

- `/catalog/programs/`
- `/catalog/po_versions/`
- `/catalog/buckets/`
- `/catalog/specializations/`
- `/catalog/modules/`
- `/catalog/denylist/`
- `/catalog/supplementary/`

Endpoints are implemented in `apps/backend/apps/catalog/api/` with schemas in `apps/backend/apps/catalog/api/schemas/`.

## Management Commands

### `seed_catalog`

Restores catalog tables from `catalog.dump` using `pg_restore` piped to `psql`.

- Command file: `apps/backend/apps/catalog/management/commands/seed_catalog.py`
- Usage: `python manage.py seed_catalog [data_root] [--jobs N]`
- Notes:
  - Requires PostgreSQL and CLI tools (`pg_restore`, `psql`, `sed`)
  - Drops existing `catalog_*` tables before restore
  - `--jobs` is accepted but ignored for streamed restores

### `export_catalog`

Exports `catalog_*` tables into `catalog.dump` (custom pg dump format).

- Command file: `apps/backend/apps/catalog/management/commands/export_catalog.py`
- Usage: `python manage.py export_catalog [data_root]`
- Notes:
  - Requires PostgreSQL and `pg_dump`
  - Exports only catalog tables (`public.catalog_*`)

## Admin Highlights

Admin registrations and custom actions live in `apps/backend/apps/catalog/admin.py`:

- Bulk semester update action for `ModuleBucket`
- Bulk PO-version assignment workflow for `DenyList`
- Unfold-based admin forms/widgets for richer editing

## Templates

Custom admin templates:

- `templates/bulk_semester_change.html`
- `templates/denylist_bulk_set_po_version.html`

## Testing

- Current test file: `apps/backend/apps/catalog/tests.py` (placeholder)
- Recommendation: add model constraint tests and API contract tests for catalog routers
