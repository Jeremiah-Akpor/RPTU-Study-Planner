# Rules App

## Language

- English (default): [README.md](README.md)
- Deutsch: [README.de.md](README.de.md)

The `rules` app defines and evaluates PO-specific planning and exam rules.

It is responsible for:

- Rule set lifecycle per PO version (`draft` / `active` / `deprecated`)
- Metric definitions (bucket-based and selector-based)
- JSONLogic-based constraints
- Exam rule evaluation (max attempts, retake deadlines, replacement validation)
- Rule export/import via PostgreSQL dumps
- Admin "Rules Studio" workflow for authoring/editing rules

## Location

- App path: `apps/backend/apps/rules`
- Django app config: `apps.rules` (`apps/backend/apps/rules/apps.py`)

## Core Models

Models live under `apps/backend/apps/rules/models/`.

- `PoRuleSet`: rules container for one `catalog.POVersion`, with status and validity window
- `Metric`: computed values used by constraints (`bucket_lp_sum` or `selector`)
- `Constraint`: JSONLogic expressions with severity and i18n message templates
- `ExamRule`: exam policy rules (`MAX_ATTEMPTS`, `RETAKE_DEADLINE`, `REPLACEMENT`) with optional scope

Model exports are defined in `apps/backend/apps/rules/models/__init__.py`.

## API Surface (Ninja)

Routers:

- `apps/backend/apps/rules/api/plan.py`
- `apps/backend/apps/rules/api/ruleset_rules.py`

Mounted in `apps/backend/apps/api/views.py` as:

- `/api/rules/plan`
- `/api/rules`

Key endpoints:

- `POST /api/rules/plan/validate`: validate arbitrary plan payload against active ruleset
- `POST /api/rules/plan/validate-me`: validate current authenticated student's normalized plan
- `POST /api/rules/`: fetch active ruleset payload (metrics, constraints, exam rules) by `po_code`

Request/response schemas are in `apps/backend/apps/rules/api/schemas/`.

## Services and Evaluation Pipeline

Service entrypoints are exported from `apps/backend/apps/rules/services/__init__.py`:

- `validate_plan` (from `plan_engine.py`)
- `evaluate_exam_rules` (from `exam_engine.py`)
- `validate_replacement_change` (from `replacement_engine.py`)

Main service modules:

- `plan_engine.py`: computes metrics, evaluates constraints, builds validation result payload
- `plan_normalize.py`: normalizes student plan shape before evaluation
- `selector_resolver.py`: evaluates selector-based metrics against plan + catalog/denylist context
- `bucket_resolver.py`: computes bucket LP sums
- `exam_engine.py`: applies active exam rules to normalized attempts/modules
- `replacement_engine.py`: validates replacement operations against scoped rules and catalog constraints

Exam-rule handlers:

- `services/exams/max_attempts.py`
- `services/exams/retake_deadline.py`

## Admin and Rule Authoring

Admin integration is in `apps/backend/apps/rules/admin.py`.

Highlights:

- Custom wizard-like add/change UI using `add_wizard.html`
- Inline formsets for metrics, constraints, and exam rules
- Dynamic empty-row endpoints for UI expansion
- Row/bulk status actions (activate / set draft)
- Read-only protection for active rulesets

Admin forms are organized in `apps/backend/apps/rules/admin_forms/`.

## Management Commands

Commands are in `apps/backend/apps/rules/management/commands/`.

- `export_ruleset`: dumps `public.rules_*` tables to `ruleset.dump`
- `seed_ruleset`: restores `ruleset.dump` into `public.rules_*` tables

Examples:

```bash
python manage.py export_ruleset [data_root]
python manage.py seed_ruleset [data_root] [--jobs N]
```

Notes:

- PostgreSQL tools are required (`pg_dump`, `pg_restore`, `psql`, `sed`)
- `seed_ruleset` drops existing `rules_*` tables before restore
- `--jobs` is accepted but ignored for streamed restore mode

## Templates and Supporting Modules

- Templates: `apps/backend/apps/rules/templates/`
- JSONLogic helper: `apps/backend/apps/rules/jsonlogic_eval.py`
- API schemas: `apps/backend/apps/rules/api/schemas/`

## Testing

Rules tests are under `apps/backend/apps/rules/test/`, including:

- selector helper/integration tests
- JSONLogic and constraint pipeline tests
- bucket LP sum integration tests
- plan constraint validation integration tests

Run targeted tests with:

```bash
python manage.py test apps.rules.test
```
