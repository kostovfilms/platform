# Platform (working name)

A streaming platform for short-form series: vertical micro-dramas today, with a
long-form catalogue planned. One backend serves a marketing site, a mobile web
app, an admin console and a Flutter app for iOS and Android.

The product name is not final. Everything brand-specific (name, domains,
colours, bundle ids) lives in [`brand/brand.json`](brand/README.md); the code
uses the neutral working name `platform`.

Forked from [MiniTV](https://github.com/xuliang2024/minitv) (MIT, © 2026
MiniTV). See [LICENSE](LICENSE).

## Stack

| Part | Path | Tech |
| --- | --- | --- |
| API | `backend/` | FastAPI, SQLAlchemy 2, Alembic, psycopg 3, PostgreSQL 16, Redis 7 |
| Marketing site | `web/` | React 18, TypeScript, Vite |
| Mobile web app | `h5/` | React 18, TypeScript, Vite |
| Admin console | `admin/` | React 18, TypeScript, Vite, Ant Design 5 |
| Mobile app | `app/` | Flutter (iOS, Android) |
| Admin CLI | `cli/platform` | Single-file Python client for the admin API |
| Media | - | Bunny Stream (HLS) and Bunny Storage; faked locally by default |
| Payments, email | - | Stripe Checkout + webhooks, Resend |

## Run it locally

Requires Docker.

```sh
cp .env.example .env        # optional; the defaults work as they are
docker compose up --build
```

| Service | URL |
| --- | --- |
| API health | http://localhost:18110/health |
| API docs | http://localhost:18110/docs |
| Admin console | http://localhost:5173 |
| Marketing site | http://localhost:5174 |
| Mobile web app | http://localhost:5175 |

The first start applies the database migrations and creates one admin account
named `admin`. Its password is generated and printed once:

```sh
docker compose logs migrate
```

Set `SEED_ADMIN_PASSWORD` in `.env` before the first start to choose it
yourself. With the default `.env`, video storage is faked (`BUNNY_MODE=fake`)
and email, payments and social sign-in are switched off until their keys are
set.

## Development

Backend tests need the PostgreSQL and Redis containers:

```sh
docker compose up -d postgres redis
docker compose run --rm --no-deps api pytest -q
```

Or on the host with Python 3.12:

```sh
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
cd backend && ../.venv/bin/pytest -q
```

Web clients, with hot reload against the API on port 18110:

```sh
cd h5 && npm ci && npm run dev      # likewise for web/ and admin/
```

Mobile app:

```sh
cd app && flutter pub get && flutter analyze && flutter test
```

### Database changes

Schema changes are made only through Alembic migrations:

```sh
cd backend && alembic revision --autogenerate -m "describe the change"
```

### Brand changes

Edit `brand/brand.json`, then run `python3 scripts/brand_sync.py`. Details and
per-environment overrides are in [`brand/README.md`](brand/README.md).

## Continuous integration

`.github/workflows/ci.yml` runs on every pull request: ruff and pytest for the
backend, typecheck and build for the three web clients, `flutter analyze` and
`flutter test` for the app, and a build of all Docker images.

## Repository layout

```
backend/    API, migrations, tests
web/ h5/ admin/   Vite clients
app/        Flutter app
brand/      brand.json, shared Vite plugin, placeholder icon
cli/        admin CLI
docker/     Dockerfiles and nginx config used by docker-compose.yml
scripts/    brand sync, placeholder icons, local helpers
docs/       documentation; docs/upstream/ holds the inherited design notes
```

## Content policy

This repository contains no third-party catalogue data and no tooling to fetch
any. Only content we own or have licensed is published on the platform.
