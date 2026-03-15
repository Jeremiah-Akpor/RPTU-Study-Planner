# Rules-App

## Sprache

- English (Standard): [README.md](README.md)
- Deutsch: [README.de.md](README.de.md)

Die `rules`-App definiert und evaluiert PO-spezifische Planungs- und Pruefungsregeln.

Sie ist verantwortlich fuer:

- Ruleset-Lifecycle pro PO-Version (`draft` / `active` / `deprecated`)
- Metrik-Definitionen (bucket-basiert und selector-basiert)
- JSONLogic-basierte Constraints
- Auswertung von Pruefungsregeln (Max-Versuche, Retake-Deadlines, Replacement-Validierung)
- Rules-Export/Import ueber PostgreSQL-Dumps
- Admin-"Rules Studio"-Workflow fuer Erstellung/Bearbeitung

## Ort

- App-Pfad: `apps/backend/apps/rules`
- Django-App-Config: `apps.rules` (`apps/backend/apps/rules/apps.py`)

## Zentrale Modelle

Modelle liegen unter `apps/backend/apps/rules/models/`.

- `PoRuleSet`: Regelcontainer fuer eine `catalog.POVersion` mit Status und Gueltigkeitsfenster
- `Metric`: berechnete Werte fuer Constraints (`bucket_lp_sum` oder `selector`)
- `Constraint`: JSONLogic-Ausdruecke mit Severity und i18n-Message-Templates
- `ExamRule`: Pruefungsregeln (`MAX_ATTEMPTS`, `RETAKE_DEADLINE`, `REPLACEMENT`) mit optionalem Scope

Model-Exporte sind in `apps/backend/apps/rules/models/__init__.py` definiert.

## API-Oberflaeche (Ninja)

Router:

- `apps/backend/apps/rules/api/plan.py`
- `apps/backend/apps/rules/api/ruleset_rules.py`

In `apps/backend/apps/api/views.py` eingebunden als:

- `/api/rules/plan`
- `/api/rules`

Wichtige Endpunkte:

- `POST /api/rules/plan/validate`: validiert beliebiges Plan-Payload gegen aktives Ruleset
- `POST /api/rules/plan/validate-me`: validiert den normalisierten Plan des aktuell authentifizierten Students
- `POST /api/rules/`: liefert aktives Ruleset-Payload (Metriken, Constraints, Exam-Rules) per `po_code`

Request/Response-Schemas liegen in `apps/backend/apps/rules/api/schemas/`.

## Services und Evaluations-Pipeline

Service-Entrypoints werden aus `apps/backend/apps/rules/services/__init__.py` exportiert:

- `validate_plan` (aus `plan_engine.py`)
- `evaluate_exam_rules` (aus `exam_engine.py`)
- `validate_replacement_change` (aus `replacement_engine.py`)

Wesentliche Service-Module:

- `plan_engine.py`: berechnet Metriken, evaluiert Constraints und baut das Validierungsresultat
- `plan_normalize.py`: normalisiert die Student-Plan-Struktur vor der Evaluation
- `selector_resolver.py`: evaluiert selector-basierte Metriken gegen Plan plus Catalog/Denylist-Kontext
- `bucket_resolver.py`: berechnet Bucket-LP-Summen
- `exam_engine.py`: wendet aktive Exam-Rules auf normalisierte Attempts/Module an
- `replacement_engine.py`: validiert Replacement-Operationen gegen Rules und Catalog-Constraints

Exam-Rule-Handler:

- `services/exams/max_attempts.py`
- `services/exams/retake_deadline.py`

## Admin und Rule-Authoring

Admin-Integration liegt in `apps/backend/apps/rules/admin.py`.

Highlights:

- Wizard-aehnliche Add/Change-UI mit `add_wizard.html`
- Inline-Formsets fuer Metriken, Constraints und Exam-Rules
- Dynamische Empty-Row-Endpunkte fuer UI-Erweiterung
- Zeilen-/Bulk-Statusaktionen (activate / set draft)
- Read-only-Schutz fuer aktive Rulesets

Admin-Forms sind unter `apps/backend/apps/rules/admin_forms/` organisiert.

## Management Commands

Commands liegen unter `apps/backend/apps/rules/management/commands/`.

- `export_ruleset`: dump't `public.rules_*`-Tabellen nach `ruleset.dump`
- `seed_ruleset`: stellt `ruleset.dump` in `public.rules_*` wieder her

Beispiele:

```bash
python manage.py export_ruleset [data_root]
python manage.py seed_ruleset [data_root] [--jobs N]
```

Hinweise:

- PostgreSQL-Tools werden benoetigt (`pg_dump`, `pg_restore`, `psql`, `sed`)
- `seed_ruleset` loescht vor dem Restore bestehende `rules_*`-Tabellen
- `--jobs` wird akzeptiert, aber bei gestreamtem Restore ignoriert

## Templates und Support-Module

- Templates: `apps/backend/apps/rules/templates/`
- JSONLogic-Helper: `apps/backend/apps/rules/jsonlogic_eval.py`
- API-Schemas: `apps/backend/apps/rules/api/schemas/`

## Tests

Rules-Tests liegen unter `apps/backend/apps/rules/test/`, unter anderem:

- selector helper/integration tests
- JSONLogic- und Constraint-Pipeline-Tests
- Bucket-LP-Sum-Integrationstests
- Plan-Constraint-Validierungs-Integrationstests

Tests gezielt ausfuehren mit:

```bash
python manage.py test apps.rules.test
```
