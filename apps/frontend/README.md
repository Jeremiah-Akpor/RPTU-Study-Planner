# Frontend (RPTU Study Planner)

This frontend is a Next.js 16 App Router application for the RPTU Study Planner.  
It provides localized onboarding and planner workflows and integrates with the backend API for auth, catalog data, and student planning.

## Tech Stack

- Next.js 16 + React 19 + TypeScript
- TanStack Query for client-side data fetching/caching
- Tailwind CSS 4 + Radix UI primitives
- App Router with language-based routes (`/de`, `/en`)

## Current Features

- Localized entry pages (`/de`, `/en`) with dictionary-based content
- Login flow via backend auth config endpoint
- Onboarding wizard (terms, program, specialization, module selections)
- Planner sections:
  - Dashboard
  - Plan
  - Calendar
  - Exams
  - Compulsory
  - Specialization
  - Supplementary
  - Progress
  - Profile
  - Settings
- Backend status fallback UIs when auth config cannot be loaded
- Local API passthrough routes:
  - `/api/health`
  - `/api/ping`

## Project Structure

- `src/app/` – App Router pages/layouts/providers
- `src/app/[lang]/` – localized routes (`de`, `en`)
- `src/app/[lang]/planner/` – planner and onboarding pages
- `src/lib/api/` – API fetcher, client/server helpers, schema parsing
- `src/lib/queries/` – TanStack Query hooks
- `src/components/` – UI and feature components

## Environment Variables

The app uses these variables during build/runtime:

- `BACKEND_URL` (server-side API base URL; used for SSR/server fetches)
- `NEXT_PUBLIC_BACKEND_URL` (client-side API base URL)
- `NEXT_PUBLIC_BASE_URL` (frontend base URL helper)
- `FRONTEND_URL` (used in Next config for `allowedDevOrigins`)

Common local values:

```env
BACKEND_URL=http://backend:8000
NEXT_PUBLIC_BACKEND_URL=http://backend:8000
NEXT_PUBLIC_BASE_URL=http://localhost:3000
FRONTEND_URL=http://localhost:3000
```

## Local Development

From `apps/frontend`:

```bash
npm install
npm run dev
```

App runs on `http://localhost:3000`.

## Available Scripts

- `npm run dev` – start development server
- `npm run build` – production build
- `npm run start` – run production server
- `npm run lint` – run ESLint

## Docker

A production Docker build is defined in `apps/frontend/Dockerfile` using Next.js standalone output.

Example build args used by the image:

- `FRONTEND_URL`
- `NEXT_PUBLIC_BACKEND_URL`

The container exposes port `3000`.
