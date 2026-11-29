# Short-series streaming platform (working name; brand in config)

## Context

New streaming platform for Europe (launch: Bulgaria; Bulgarian and English).
The name is not chosen yet - candidates are **FlixSaga** and **TakeShort**. So
**never hard-code a name**: everything brand-specific (name, logo, colours,
domain, emails, bundle id) comes from `brand/brand.json` plus `BRAND_*` env
overrides, with the neutral working name `platform`. See `brand/README.md`.

Forked from **MiniTV** (https://github.com/xuliang2024/minitv, MIT, © 2026
MiniTV - keep the copyright notice). All fixes are ours; upstream is read-only
(`upstream` remote, push disabled).

Stack:
- Backend: FastAPI, SQLAlchemy 2, Alembic, psycopg 3, PyJWT; PostgreSQL 16, Redis 7
- Web (site, h5, admin): React 18, TypeScript 5, Vite 5, Ant Design 5
- Mobile: Flutter (iOS and Android)
- Media: Bunny Stream (HLS), Bunny Storage/Optimizer; `BUNNY_MODE=fake` by default
- Payments: Stripe Checkout + webhooks; email: Resend
- Present: episodes, scheduled publishing, signed HLS URLs, unlocking (free /
  coins / membership), append-only coin ledger, check-in, tasks, comments with
  AI moderation, supplier role, RBAC admin, API keys, audit logs, finance
- Missing: IAP (StoreKit/Play Billing), ads, DRM, i18n

## Decisions (fixed)

1. **Several formats in one platform:** vertical micro-dramas (9:16, 1-3 min
   episodes, 60-100 episodes) **and** a long-form catalogue (16:9 films and
   series with seasons). The data model must allow new formats without
   migration pain.
2. **Three production types:** live action, AI-generated, hybrid. Every title
   and episode carries its type; AI content is visibly labelled (EU AI Act,
   Art. 50).
3. **Monetisation per format:** micro-dramas - coins per episode, VIP,
   rewarded ads; long-form - subscription and per-title rental. Payments:
   RevenueCat (StoreKit 2 / Google Play Billing) + Stripe (web/PWA and EU
   link-out), all in one server-side ledger. Coin prices are also shown in EUR.
4. **Regulation the code must support:** GDPR (cookie consent, account
   deletion, export), DSA (comment reporting, statement of reasons on
   removal), AVMSD ("European work" flag, catalogue share report, prominence),
   age ratings and parental controls.
5. **No third-party content:** no integrations, scrapers or links to
   catalogues of DramaBox, ReelShort and the like; only our own or licensed
   content.

## Milestones (in order, each on its own branch + PR)

- **M0 - Foundation:** fork runs locally with `docker compose up`; CI (lint +
  tests for backend, web, Flutter); central brand config; English README.
- **M1 - Security audit:** auth/sessions, signed HLS URLs, Stripe webhooks,
  coin ledger races, admin RBAC, rate limiting, CORS, vulnerable
  dependencies, secrets in the repo -> `docs/security-audit.md` with
  prioritised findings + fixes for the critical ones.
- **M2 - i18n:** bg/en in all clients and API messages; content language and
  subtitles per episode; EUR.
- **M3 - Content model:** `format`, `orientation`, `production_type`,
  `ai_generated`, `european_work`, `age_rating`, seasons; two player modes;
  home sections per format.
- **M4 - Monetisation per format:** RevenueCat IAP with server verification;
  subscriptions and rentals; rewarded ads with server-side reward validation.
- **M5 - Compliance:** cookie consent, account deletion/export, comment
  reporting (DSA), parental controls, "% European works" admin report.
- **M6 - Production:** deployment, real Bunny keys, PostgreSQL backups,
  monitoring and logs, analytics events.
- **M7 - Store release:** App Store / Google Play preparation.

## Working rules

- Start every milestone with a **short plan** (files, migrations, risks) and
  wait for approval before writing code.
- Migrations only through Alembic; never change the schema by hand and never
  edit an existing migration.
- Money and coins: only the server decides a balance; every operation is
  idempotent and written to the ledger; no trusted client values.
- Secrets only in `.env` (`.env.example` carries no values); never in git.
- Tests for every change to payments, ledger, auth and permissions.
- Commit messages and code in English; explanations to the user in Bulgarian.
- If something in the inherited code is unclear or risky, ask instead of
  assuming.

## Commands

```sh
docker compose up --build                              # whole stack
docker compose run --rm --no-deps api pytest -q        # backend tests (needs postgres + redis up)
(cd web && npm run build)                              # typecheck + build; same for h5/, admin/
python3 scripts/brand_sync.py                          # after editing brand/brand.json
(cd app && flutter analyze && flutter test)            # mobile
```

## State

M0 done on branch `m0-foundation`. Known leftovers are listed in the M0 pull
request description. Inherited design notes (Chinese) are in `docs/upstream/`.
