# RPTU Study Planner

![RPTU Study Planner hero](img/hero.png)

RPTU Study Planner is a full-stack study-planning system for the B.Sc. Informatik program at RPTU.  
It combines a formal, PO-versioned rule model with plan validation, onboarding workflows, exam-rule checks, and authenticated student-facing APIs.

## What Is Implemented

- PO-scoped academic catalog:
  - programs, PO versions, buckets and PO bucket hierarchy
  - modules, module-bucket mappings
  - specializations and PO specialization options
  - denylist and crosswalk data
- Rule system:
  - rulesets (`draft`/`active`/`deprecated`)
  - metrics (`bucket_lp_sum`, `selector`)
  - JSONLogic constraints with severity and localized messages
  - exam rules (`MAX_ATTEMPTS`, `RETAKE_DEADLINE`, `REPLACEMENT`)
- Validation pipeline:
  - plan normalization and enrichment
  - selector and bucket metric computation
  - constraint evaluation
  - exam-rule evaluation
  - replacement-change validation
- Student domain:
  - onboarding flow (terms, program, specialization, module picks)
  - planned modules, custom modules, exam attempts
  - module replacement history and access/role state
  - exam plan export templates (CSV/HTML/PDF path)
- Frontend:
  - Next.js app with localized routes (`/de`, `/en`)
  - planner sections (dashboard, plan, calendar, exams, progress, profile, settings)
  - backend auth/session integration


## Interface Preview

### Dashboard
![Planner dashboard](img/dashboard.png)

### Login
![Login screen](img/login.png)

### Admin Overview
![Admin overview](img/admin.png)

### Admin Dashboard
![Admin dashboard](img/admin_dashboard.png)

## Architecture

- `apps/backend`: Django 5 + Django Ninja API + PostgreSQL + Redis cache.
- `apps/frontend`: Next.js 16 App Router + TypeScript + TanStack Query.
- `Infra/docker-compose.yaml`: local stack orchestration (`db`, `redis`, `backend`, `frontend`, `nginx`, `adminer`).
- Nginx fronts backend and frontend on one public local port.

## Quickstart (Docker)

1. Clone:
```bash
git clone https://github.com/Jeremiah-Akpor/RPTU-Study-Planner.git
cd RPTU-Study-Planner
```

2. Prepare runtime files:
```bash
mkdir -p Infra/secrets
cp Infra/secrets_example/.env.init_user Infra/secrets/.env.init_user

# The repository currently contains ".env.example " (with trailing space).
# This command works for both variants:
if [ -f "Infra/.env.example " ]; then
  cp "Infra/.env.example " Infra/.env
else
  cp Infra/.env.example Infra/.env
fi
```

All runtime configuration is local to `Infra/`. The copied `Infra/.env` and `Infra/secrets/.env.init_user` files are intended for local setup and should not be committed.

3. Adjust `Infra/.env` (minimum):
- `DJANGO_SECRET_KEY`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DJANGO_RUN_MODE` (`dev` or `prod`)
- `AUTH_MODE` (`local` or `oidc`)
- OIDC settings (`OIDC_*`) if `AUTH_MODE=oidc`

4. Start the stack:
```bash
cd Infra
docker compose up --build
```

5. Open:
- Frontend via Nginx: `http://localhost:8001`
- API health: `http://localhost:8001/api/health/`
- Ninja API docs: `http://localhost:8001/api/docs`
- Django admin (default path): `http://localhost:8001/rptu-sp-admin/`
- Adminer: `http://localhost:8480`

## Initial Superuser

Bootstrap credentials are read once from:
- `Infra/secrets/.env.init_user`

Template:
```ini
DJANGO_SUPERUSER_USERNAME=planner_admin
DJANGO_SUPERUSER_EMAIL=you@example.com
DJANGO_SUPERUSER_PASSWORD=change_me_now
```

On first successful startup, the entrypoint consumes this file and removes it.

## API Surface (High-Level)

Mounted under `/api/`:
- `/catalog/...`
- `/rules/plan/...`
- `/rules/...`
- `/student/...`
- `/health/`

Auth/session utility endpoints:
- `/auth/config/`
- `/auth/csrf/`
- `/auth/session/login/`
- `/auth/session/logout/`
- `/auth/me/`

## Data and Seeding Behavior

Backend startup (`apps/backend/entrypoint.sh`) performs:
- wait for PostgreSQL
- static collection + migrations
- ensure auth settings
- ensure terms and exam plan templates
- seed data restore from `/app/seed_bundle` into `/app/data` when the local runtime data directory is empty
- `seed_data` import if DB has no `Program` rows (or when `DJANGO_FORCE_SEED_IMPORT=yes`)

Relevant env vars:
- `DJANGO_PO_DATA_PATH` (default `/app/data`)
- `DJANGO_SEED_DATA_PATH` (default `/app/seed_bundle`)
- `DJANGO_FORCE_SEED_IMPORT` (`yes|no`)

## Repository Structure

- `apps/backend/`: Django project and domain apps (`core`, `catalog`, `rules`, `student`)
- `apps/frontend/`: Next.js frontend
- `Infra/`: compose stack, env/secrets, nginx templates, local volumes
- `Infra/data/`: local runtime data directory generated or populated during backend setup; it is mounted into the backend container but is not tracked in the repository


## Development Notes

- Run stack from `Infra/`:
```bash
docker compose up --build
```

- Run backend tests (example):
```bash
docker compose exec backend python manage.py test apps.rules.test
```

- Stop stack:
```bash
docker compose down
```
