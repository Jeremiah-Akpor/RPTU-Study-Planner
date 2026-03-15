# Catalog-App

## Sprache

- English (Standard): [README.md](README.md)
- Deutsch: [README.de.md](README.de.md)

Die `catalog`-App ist das zentrale akademische Katalog-Modul im Backend. Sie verwaltet und liefert:

- Studiengänge
- PO-Versionen (Versionen der Prüfungsordnung)
- Buckets und PO-spezifische Bucket-Zuordnungen
- Module und Modul-zu-Bucket-Verknüpfungen
- Spezialisierungen und Spezialisierung-zu-Modul-Verknüpfungen
- Denylist-Regeln und Modul-Crosswalks

## Ort

- App-Pfad: `apps/backend/apps/catalog`
- Django-App-Label: `catalog`
- App-Config: `apps.catalog` (`apps/backend/apps/catalog/apps.py`)

## Zentrale Domain-Modelle

- `Program`: Studiengänge (`code`, `name`)
- `POVersion`: versionierte Prüfungsordnungen pro Studiengang (`year`, `status`, Gültigkeitsdaten)
- `Bucket`: globale Curriculums-Buckets pro Studiengang
- `PoBucket`: PO-spezifische Platzierung/Baumstruktur von Buckets (`bucket_type`, `purpose`, `parent`)
- `Module`: Modulkatalogeinträge (Credits, Typ, Status, Angebotssemester, Sprache, Workload)
- `ModuleBucket`: verknüpft Module mit Buckets inkl. Empfehlung für `ws_semester` / `ss_semester`
- `Specialization`: globale Spezialisierungen pro Studiengang
- `SpecModule`: verknüpft Module mit Spezialisierungen
- `POSpecializationOption`: erlaubte Spezialisierungen für eine bestimmte PO-Version
- `DenyList`: ausgeschlossene Module auf Studiengangs- oder PO-Ebene
- `Crosswalk`: Modul-Substitutions-/Äquivalenzregeln (global oder PO-spezifisch)

## API-Oberfläche (Ninja)

Die Catalog-Router sind in `apps/backend/apps/api/views.py` unter `/api/catalog/...` eingebunden:

- `/catalog/programs/`
- `/catalog/po_versions/`
- `/catalog/buckets/`
- `/catalog/specializations/`
- `/catalog/modules/`
- `/catalog/denylist/`
- `/catalog/supplementary/`

Die Endpunkte liegen in `apps/backend/apps/catalog/api/`, die Schemas in `apps/backend/apps/catalog/api/schemas/`.

## Management Commands

### `seed_catalog`

Stellt Catalog-Tabellen aus `catalog.dump` wieder her (`pg_restore` per Pipe nach `psql`).

- Command-Datei: `apps/backend/apps/catalog/management/commands/seed_catalog.py`
- Nutzung: `python manage.py seed_catalog [data_root] [--jobs N]`
- Hinweise:
  - Benötigt PostgreSQL und CLI-Tools (`pg_restore`, `psql`, `sed`)
  - Löscht bestehende `catalog_*`-Tabellen vor dem Restore
  - `--jobs` wird akzeptiert, bei gestreamten Restores aber ignoriert

### `export_catalog`

Exportiert `catalog_*`-Tabellen in `catalog.dump` (custom pg dump format).

- Command-Datei: `apps/backend/apps/catalog/management/commands/export_catalog.py`
- Nutzung: `python manage.py export_catalog [data_root]`
- Hinweise:
  - Benötigt PostgreSQL und `pg_dump`
  - Exportiert nur Catalog-Tabellen (`public.catalog_*`)

## Admin-Highlights

Admin-Registrierungen und Custom Actions liegen in `apps/backend/apps/catalog/admin.py`:

- Bulk-Semester-Update für `ModuleBucket`
- Bulk-Workflow zum Setzen der PO-Version für `DenyList`
- Unfold-basierte Admin-Formulare/Widgets für komfortableres Editing

## Templates

Eigene Admin-Templates:

- `templates/bulk_semester_change.html`
- `templates/denylist_bulk_set_po_version.html`

## Tests

- Aktuelle Testdatei: `apps/backend/apps/catalog/tests.py` (Platzhalter)
- Empfehlung: Constraint-Tests für Modelle und API-Contract-Tests für die Catalog-Router ergänzen
