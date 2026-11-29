# Brand configuration

The product name is not decided yet, so nothing in the code hard-codes one.
`brand.json` is the single source of truth for everything brand-specific; the
neutral working name is `platform`.

| Key | Used for |
| --- | --- |
| `name`, `legalName` | UI copy, page titles, email subjects, privacy page |
| `slug` | HTTP User-Agent strings |
| `domain`, `urls.*` | CORS allow-list, links between clients, Stripe return URL, share links |
| `emails.*` | Contact addresses on the privacy page |
| `colors.*` | Theme colours in web, h5, admin and the mobile app |
| `media.imageCdnHost` | Host of the Bunny image pull zone (enables thumbnail resizing) |
| `app.*` | Mobile display name, iOS bundle id, Android application id, iOS Google client id |
| `assets/icon.svg` | Favicon and in-page mark for the three web clients |

## Changing the brand

1. Edit `brand.json` (and replace `assets/icon.svg`).
2. Run `python3 scripts/brand_sync.py` to regenerate the Flutter/iOS files.
3. Optionally run `python3 scripts/render_placeholder_icons.py`, or replace
   the launcher icons under `app/android` and `app/ios` with real artwork.

CI fails if step 2 was skipped.

## Per-environment overrides

Any value can be overridden without editing the file. The JSON path becomes an
upper-snake-case variable prefixed with `BRAND_`:

| JSON path | Variable |
| --- | --- |
| `name` | `BRAND_NAME` |
| `urls.site` | `BRAND_URLS_SITE` |
| `app.iosBundleId` | `BRAND_APP_IOS_BUNDLE_ID` |

An empty variable is ignored. Where the override is read:

- **Backend** - process environment / `.env` (`backend/app/brand.py`).
- **Web, h5, admin** - environment of the `vite build` / `vite dev` process
  (`brand/vite-plugin.ts`). Values are compiled into the bundle.
- **Mobile app** - `--dart-define=BRAND_NAME=...` for Dart strings; the
  environment of the Gradle build for the Android application id and label;
  environment of `scripts/brand_sync.py` for the iOS bundle id. Colours in the
  mobile app are only read from `brand.json`.

## Not covered

Database trigger names created by the inherited migrations still carry the
upstream prefix (`minitv_assert_*`). They are internal, never shown to users,
and are left alone because schema changes go through new Alembic migrations.
