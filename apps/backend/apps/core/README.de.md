# Core-App

## Sprache

- English (Standard): [README.md](README.md)
- Deutsch: [README.de.md](README.de.md)

Die `core`-App stellt gemeinsame Grundlagen fuer das Backend bereit, darunter:

- Gemeinsame Basis-Modelle
- Zustand fuer Authentifizierungsmodus und Einstellungen
- Speicherung der Nutzungsbedingungen
- Speicherung von Exam-Plan-Templates
- Wiederverwendbare API-Schema- und Pagination-Helfer
- App-uebergreifende Domain-Lookup-Helfer fuer Rules- und Student-Flows
- Admin-Settings-UI und operative Management-Commands

## Ort

- App-Pfad: `apps/backend/apps/core`
- Django-App-Config: `apps.core` (`apps/backend/apps/core/apps.py`)

## Zentrale Modelle

- `TimeStampedModel` (abstrakt): gemeinsame Felder `created_at` / `updated_at`
- `AuthSettings`: globaler Auth-Modus (`local` oder `oidc`) und `student_only_idp`-Schalter
- `TermsAndConditions`: versionierte EN/DE-Markdown-Texte mit `is_active`
- `ExamPlanTemplate`: persistierte CSV/HTML-Templates fuer den Exam-Plan-Export

Modelldefinitionen liegen in `apps/backend/apps/core/models.py`.

## Admin-Verantwortung

Admin-Registrierung und Settings-Workflow liegen in `apps/backend/apps/core/admin.py`.

Wichtige Funktionen:

- Zentrale Settings-Seite ueber `AuthSettingsAdmin.settings_view`
- Auswahl des Authentifizierungsmodus
- Auswahl der aktiven Terms-Version (setzt EN- und DE-Inhalt voraus)
- Bearbeitung der Exam-Plan-CSV/HTML-Templates
- Upload eines Exam-Plan-Logos
- Vorschau/Download des Exam-Plans als CSV, HTML und PDF

## Wiederverwendbare Shared-Module

### `schemas.py`

Gemeinsame API-Schemas, die in Catalog-Endpunkten verwendet werden:

- `FilterSchema`: Basis fuer Pagination/Filter-Input
- `ListMeta`: Metadaten-Wrapper fuer paginierte Responses

Datei: `apps/backend/apps/core/schemas.py`

### `utils/`

- `auth_settings.py`: Runtime-Getter fuer Auth-Modus und OIDC-Settings mit sicherem DB-Fallback
- `pagination.py`: Queryset-Pagination-Helfer (`_paginate`)
- `data_picker.py`: Aufloesung des Standard-Data-Roots plus interaktive/nicht-interaktive Verzeichnis-Auswahl

Dateien:

- `apps/backend/apps/core/utils/auth_settings.py`
- `apps/backend/apps/core/utils/pagination.py`
- `apps/backend/apps/core/utils/data_picker.py`

### `methods/`

App-uebergreifende Lookup-Helfer, die von `student`, `rules` und `rules.services` genutzt werden:

- Aktive-PO-Lookup: `_get_active_po_version`
- Aktive-Ruleset-Lookup: `_get_active_ruleset`
- Modul- und Bucket-Lookup: `get_module_by_code`, `get_module_bucket`, `get_parent_bucket`
- Custom-Module-Lookup: `get_custom_module_by_code`

Dateien liegen unter `apps/backend/apps/core/methods/`.

## Management Commands

Commands liegen unter `apps/backend/apps/core/management/commands/`.

- `ensure_auth_settings`: erstellt initiale `AuthSettings` aus Django-Settings/.env
- `ensure_terms`: stellt sicher, dass eine Terms-Version aus Markdown-Dateien vorhanden ist (optional `--activate`)
- `load_terms`: importiert/aktualisiert Terms-Markdown in die DB (optional `--activate`)
- `ensure_exam_plan_templates`: seedet Standard-CSV/HTML-Templates fuer den Exam-Plan in die DB
- `seed_data`: orchestriert Restore von Catalog/Ruleset- (optional Student-) Dumps
- `export_data`: orchestriert Export von Catalog/Ruleset- (optional Student-) Dumps

Beispiel:

```bash
python manage.py ensure_auth_settings
python manage.py ensure_terms --activate
python manage.py ensure_exam_plan_templates
python manage.py seed_data
python manage.py export_data
```

## Template Tags

Core-Template-Tags unter `apps/backend/apps/core/templatetags/`:

- `language_switch.py`: berechnet Redirect-Pfade fuer den Sprachwechsel
- `navutils.py`: aktive Navigations-Helfer (`is_active_path`, `has_active_path`)

## Test-Status

- Aktuelle Testdatei: `apps/backend/apps/core/tests.py` (Platzhalter)
- Empfohlene Ergaenzungen:
  - Model-Constraint-Tests (`TermsAndConditions`, `AuthSettings`)
  - Command-Tests fuer `ensure_*` und Terms-Import-Flows
  - Tests fuer Admin-Settings-View und Template-Preview
