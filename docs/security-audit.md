# Security audit (M1)

Date: 2026-11-29. Scope: the code on branch `m0-foundation` (upstream MiniTV
`main` plus the M0 changes). This is a source review; nothing was attacked or
load-tested, and no production environment exists yet. **No fixes are included
in this document** — each finding lists a proposed fix to be approved
separately.

## How it was done

- Backend (`backend/app`, about 13,500 lines) read in three passes by area:
  authentication and sessions; payments and the coin ledger; playback, uploads
  and authorisation. Every finding below was then re-checked against the cited
  lines.
- Dependencies: `pip-audit` on `backend/requirements.txt`, `npm audit` on the
  three web clients.
- Secrets: pattern search over all 275 commits of the repository history.
- Clients and configuration: token storage, transport settings, Docker and
  compose files.

Not covered: the Flutter and web client code beyond the points listed in
section 5, the admin CLI (`cli/platform`), Stripe/Bunny/Resend account
configuration, and anything that needs a running attacker (timing
measurements, race reproduction). Items that could not be confirmed from code
are marked **not confirmed**.

## Summary

No finding is rated Critical: there is no authentication bypass, no way for a
client to set a price or a balance, and no secret in the repository. The coin
ledger and the Stripe webhook are built soundly (see "What is already right").

The findings that matter most before real users and real money:

| ID | Severity | Finding |
| --- | --- | --- |
| AUTH-1 | High | Email login codes can be guessed at scale: no per-IP limit, attempts reset with each new code |
| AUTH-2 | High | User sessions last 30 days and cannot be revoked; there is no logout |
| PAY-1 | High | Refunds, disputes and chargebacks are ignored: the membership stays, the supplier is still paid |
| MEDIA-1 | High | A supplier can replace video and metadata after approval and before publishing, bypassing review |
| MEDIA-2 | Medium | Comment moderation sends our API key and all comments to a third-party gateway by default, and the address is freely changeable |
| MEDIA-3 | Medium | Region restrictions trust a country the client sends, and are skipped when it sends none |
| MEDIA-4 | Medium | Subtitles of paid episodes are probably downloadable without a token |
| MEDIA-5 | Medium | A comment can talk the AI moderator into approving it |
| MEDIA-6 | Medium | Anyone can inflate play counts and rankings; `ops` can change episode prices |
| PAY-2 | Medium | Reward coins can be farmed: "episode completed" and "ad watched" are accepted on the client's word |
| PAY-3 | Medium | The `ops` role can set any reward to 1,000,000 coins |
| AUTH-3 | Medium | Admin login has no brute-force protection |
| AUTH-4 | Medium | Facebook sign-in merges into an existing account by email without proof the email is verified |
| AUTH-5 | Medium | API keys without the `billing` scope can grant coins and memberships |
| CFG-1 | Medium | Five secrets fall back to values that are public in the source |
| CFG-2 | Medium | Android app allows unencrypted HTTP; session token stored in plain preferences |

Severity scale: **Critical** — exploitable now for money, accounts or content
without preconditions; **High** — real loss or takeover with a realistic
precondition; **Medium** — needs a further condition or has bounded impact;
**Low** — hardening; **Info** — worth knowing, no action required.

---

## 1. Authentication, sessions, API keys

Sessions are **not JWTs**. User and admin sessions are opaque random tokens
(`secrets.token_urlsafe(32)`) stored in Redis. PyJWT is used only to verify
Google and Facebook ID tokens. The M1 checklist items "JWT expiry, refresh,
secret rotation" therefore translate to session lifetime and revocation.

### AUTH-1 — Email codes can be guessed at scale (High)

- `backend/app/modules/account/service.py:134` — codes are 6 digits.
- `:167` — the 5-attempt limit is per code row; `:178-183` allows 5 new codes
  per hour per email and purpose. A new code brings a fresh 5 attempts, so the
  real budget is 25 guesses per hour per email.
- `backend/app/modules/public_flow.py:193-262` — neither the send endpoint nor
  the three verify endpoints is limited by IP or globally. The backend never
  reads the client address at all.
- `account/service.py:160-170` — the attempt counter is read, compared and
  written without a row lock, so parallel requests each get their own 5 tries.

Impact: with a list of 10,000 user emails, one machine gets about 250,000
guesses per hour against a 1,000,000 space — roughly one account (wallet and
membership) every four hours. The same endpoint also sends unlimited email at
our cost.

Proposed fix: per-IP and global limits on send and verify; a per-email failure
counter in Redis that survives re-issuing a code; lock the row (or increment
atomically) before comparing.

### AUTH-2 — User sessions cannot be revoked (High)

- `account/service.py:263-266` — fixed 30-day lifetime, no refresh or rotation.
- No `/v1/auth/logout` exists; `resolve_user` (`:420-426`) only looks the
  token up.
- `User` has no status column, so an account cannot be suspended.
- `backend/app/modules/ops/flow_router.py:1960-1987` — an admin changing a
  user's email does not end that user's sessions.

Impact: a leaked token works for 30 days and nobody — user or admin — can
stop it. This also blocks GDPR account deletion (M5) from being effective.

Proposed fix: track each user's tokens in a Redis set; add logout and
logout-everywhere; revoke on email change, suspension and deletion; add a
user status.

### AUTH-3 — Admin login has no brute-force protection (Medium)

- `backend/app/modules/ops/router.py:257-266` — no limiter, lockout or record
  of failed attempts.
- `backend/app/modules/ops/service.py:77-81` — an unknown username returns
  before the password hash is computed, so valid usernames can be told apart
  by response time (**timing not measured**).
- Password policy is 8+ characters; the first account is named `admin`.

Proposed fix: per-username and per-IP failure counters with backoff; always
run the hash; log failed logins to the audit log.

### AUTH-4 — Facebook sign-in merges by email (Medium)

- `account/service.py:371` — merging is on unless `FACEBOOK_LINK_BY_EMAIL=0`.
- `:401-410` — a new Facebook identity is attached to whichever user already
  has that email.
- `backend/app/modules/account/facebook.py` — Facebook supplies no
  "email verified" signal (the module's own docstring says so). Google, by
  contrast, is handled correctly: unverified emails are dropped.

Impact: if Facebook returns an address its user never confirmed, that user
gets into the existing account. **Not confirmed** whether Facebook does this
today; it is provider behaviour.

Proposed fix: default to no merging, or send a code to the address before
linking.

### AUTH-5 — API key scopes miss money routes (Medium)

- `backend/app/modules/ops/api_keys.py:65-67` — the `billing` scope is decided
  by a path pattern that does not match `POST /admin/v1/users/{id}/coins`,
  `/users/{id}/membership`, `/settlements/*` or `/suppliers/{id}/share`.
  Those fall through to plain `write` (`:125-127`), which is in the default
  scope set.

Impact: a leaked key created with default scopes on an admin account can
grant coins and memberships. The role check still applies.

Proposed fix: declare the required scope on each route instead of by pattern.

### AUTH-6 — Keys can reach credential management (Low)

- `api_keys.py:106-108` says the password change "must never be reachable
  with a key", but the code only requires the `staff` scope;
  `ops/router.py:283-287` accepts keys.
- `backend/app/modules/ops/api_key_router.py:198-203` — a key with `staff`
  scope can create a new, full-scope, non-expiring key.
- `api_keys.py:137` — a key stored with an empty scope list has every scope.

Proposed fix: make password and key management session-only, as the partner
API already does.

### AUTH-7 — Smaller items (Low)

- Codes are stored as unsalted SHA-256 (`account/service.py:138`); with a
  1,000,000 space anyone who can read the table recovers them instantly.
- Only the newest code row is checked and deleted (`:160-171`); after it is
  used, an older unexpired code becomes valid again.
- The send limiter does `INCR` then `EXPIRE` separately (`:179-181`); a crash
  between them locks that email out permanently.
- Request bodies take `email: str` with no format or length check.
- Google and Facebook ID tokens are accepted without a nonce, so a captured
  unexpired token can be replayed.
- Admin passwords use PBKDF2-SHA256 with 120,000 iterations
  (`ops/service.py:56`); current guidance is 600,000.
- Session tokens are stored unhashed as Redis keys: read access to Redis
  yields every live session.
- Partner password change skips the password policy and writes no audit row
  (`ops/partner_router.py:339-352`).

### Rate limiting and CORS

- Only two limits exist in the whole backend: code sends per email, and
  requests per API key (600/min, deliberately fail-open). Nothing is keyed on
  IP. Proposed: a small shared limiter (Redis) applied to login, codes,
  checkout, comments and reward claims, plus trusted-proxy handling for the
  client address.
- CORS (`backend/app/main.py`) uses an explicit origin list from the brand
  config, no wildcard. All credentials are `Authorization: Bearer` headers,
  not cookies, so there is no CSRF surface. The default brand URLs are
  `localhost`; production must override `BRAND_URLS_*` (Info).

---

## 2. Payments, Stripe webhooks, coin ledger

Coins cannot be bought today: Stripe sells only memberships. Every coin comes
from a reward or an admin adjustment, which is why reward abuse (PAY-2, PAY-3)
is the main ledger risk.

### PAY-1 — Refunds and chargebacks are ignored (High)

- `backend/app/modules/billing/service.py:1143-1167` — the webhook handles
  checkout completion and subscription create/update/delete; every other
  event type is acknowledged and dropped.
- Nothing in the code ever sets `Order.status = "refunded"` or
  `Order.refunded_at`, although `backend/app/modules/ops/settlements.py:67`
  filters on it.

Impact: a buyer who is refunded or wins a dispute keeps the membership for
its full term, and the supplier is still paid their share of that order.

Proposed fix: handle `charge.refunded` and `charge.dispute.created`; mark the
order, shorten `pass_end` or cancel the subscription; add tests.

### PAY-2 — Reward coins can be farmed (Medium)

- `public_flow.py:171-174` — `/v1/playback/complete` records whatever
  `episode_id` and `position_seconds` the client sends;
  `backend/app/modules/account/tasks.py:54-60` counts any such row with a
  position above zero.
- `account/service.py:461-470` — `/v1/me/ad-reward` pays on a bare request;
  no ad network confirms anything.
- Each new email account also receives a sign-up bonus.

Impact: a script collects the full daily allowance on any number of accounts
and unlocks paid episodes without paying. This directly undermines the
rewarded-ads plan for M4.

Proposed fix: count a completion only for a published episode the user may
watch, with a position near its duration; pay ad rewards only on the ad
network's server-to-server callback (planned for M4 — until then, disable the
endpoint).

### PAY-3 — `ops` role can mint coins via reward settings (Medium)

- `ops/flow_router.py:1609-1610` — `POST /admin/v1/rewards/config` is open to
  the content roles (`ops`, `admin`), while direct coin adjustment is
  admin-only.
- `account/service.py:41` — the only bound is 1,000,000 per reward.

Proposed fix: restrict to admin (or finance) and lower the cap.

### PAY-4 — Late Stripe events can revive a cancelled membership (Low)

- `billing/service.py:897-906` ignores a stale "active" event for a cancelled
  row, but the caller (`:1128-1138`) then clears `canceled_at`, the field the
  guard relies on. A second late event reactivates the row.
- Needs two delayed or retried events after a cancellation; a user cannot
  trigger it at will. **Not reproduced.**

Proposed fix: re-fetch the subscription from Stripe on each event, or make the
guard's "ignored" result stop the caller.

### PAY-5 — Stripe event ids are not stored (Low)

- `billing/service.py:1143-1146` never reads the event id. Duplicate safety
  relies on each handler; that holds for granting value, but
  `_activate_from_checkout` rewrites `paid_at` on every delivery (`:982-983`),
  which can move an order into a later settlement month.

Proposed fix: a `stripe_events` table with a unique event id, checked first;
set `paid_at` only once.

### PAY-6 — Checkout return URLs come from the client (Low)

- `billing/service.py:785-786` passes client-supplied `success_url` and
  `cancel_url` to Stripe unchecked, so a genuine checkout link for our
  merchant can end on any site.

Proposed fix: ignore them or allow only our own origins and app scheme.

### PAY-7 — Legacy pay webhook (Low while unset)

- `POST /v1/billing/webhook` (`public_flow.py:412-420`) grants a membership to
  the `user_id` in the body when the HMAC matches `PAY_WEBHOOK_SECRET`. It
  fails closed while the secret is empty (the upstream fix of 2026-11-14), has
  no timestamp, and is used only by tests.

Proposed fix: delete the route.

### PAY-8 — Smaller items (Low)

- Unlock charges coins for an episode that is free
  (`backend/app/modules/wallet/service.py:76-89` never applies
  `free_episode_count`).
- Two concurrent unlocks, check-ins or ad claims end in an uncaught
  `IntegrityError` (HTTP 500). **No double spend or double credit**: the
  unique constraints hold.
- The ledger and audit log are append-only by convention; no database trigger
  prevents UPDATE or DELETE.
- Admin coin adjustment has no upper bound and no idempotency key
  (`ops/flow_router.py:2026-2061`); a double click credits twice.
- Supplier attribution of a purchase (`source_drama_id`) is supplied by the
  client.
- Settlement regenerate and confirm can race; totals mix currencies under one
  label.
- "Today" for rewards and finance is the Los Angeles day
  (`account/service.py`), which is wrong for a European service (Info; fix
  with M2).

### What is already right

- Stripe signature: HMAC-SHA256 over timestamp and raw body, constant-time
  compare, 300-second tolerance; fails closed when the secret is unset.
- User, plan and price for a checkout come from the server; the client picks
  only the plan code.
- Every balance change locks the wallet row first; the balance cannot go
  negative (database CHECK); ledger `biz_key`, idempotency keys, entitlements
  and transaction ids are unique in the database.
- Idempotency keys are scoped per user; unlock prices are server-side;
  unpublished content cannot be unlocked; members are never charged.
- Reward amounts and dates are server-side; once-per-day is enforced by
  unique constraints.
- Coin adjustment, membership grant/revoke and price changes are admin-only
  and written to the audit log in the same transaction.

---

## 3. Playback, uploads, authorisation, comments

**Signed HLS URLs.** The server checks the viewer's entitlement (free episode,
unlocked with coins, or active membership) before it signs anything
(`backend/app/modules/playback/service.py:133-159`). No public list or detail
response contains a playback URL or a Bunny video id. No route was found by
which a guest or non-paying user gets a playable URL for a locked episode.

- Lifetime is 300 seconds; the signing helper refuses longer.
- The signature covers the video directory and the expiry. It is **not bound
  to the user, IP or country**, so a URL can be shared for up to 5 minutes.
- One token covers every rendition, so `MEMBER_ONLY_1080` only hides 1080p
  from the menu; a non-member's token still plays it (Low).
- **Not confirmed (Bunny dashboard settings, not visible in code):** that
  token authentication is switched on for the Stream pull zone. If it is not,
  every video is public to anyone with its id. Check this before launch.
- Unpublishing a single episode does not purge the CDN; only unpublishing a
  whole title does (Low).

**Tenant isolation and RBAC.** Every `/partner/v1` route that takes an id
filters by the caller's `supplier_id`; no cross-supplier access was found.
Partner credentials cannot reach `/admin/v1`. Roles are re-read from the
database on every request. The only admin route without authentication is the
login itself. No SQL injection, command execution or unsafe deserialisation
was found; all queries are parameterised.

### MEDIA-1 — Supplier can swap content after approval (High)

- `backend/app/modules/ops/partner_router.py:221-235` — a supplier may edit a
  title while it is a draft and not `pending`. Approval
  (`backend/app/modules/ops/review_router.py:166-176`) changes only
  `review_state`; the title stays a draft, so it is editable again.
- `partner_router.py:542-545` — an edit resets the verdict only when it was
  `rejected`, not when it was `approved`.
- `review_router.py:251-271` — publishing checks only that the state is
  `approved`.

Impact: after an operator approves clean content, the supplier uploads a
different video (or changes title, synopsis, cover, free-episode count), and
the operator's "publish" click puts the unreviewed version live. Review is the
only control on supplier content — and under the project's "own or licensed
content only" rule it is the control that matters most.

Proposed fix: lock the title once approved, or reset the verdict on every
supplier change; add a test for each mutation route. The scheduled-publish
path (`backend/app/modules/content/publish_service.py:120-137`) skips the
review check as well and needs the same gate (Low; staff-only).

### MEDIA-2 — Moderation key and comments go to a third-party host by default (Medium)

- `backend/app/modules/social/moderation.py:56-57, 131-132` — when
  `OPENAI_BASE_URL` is unset, requests go to `https://codex.apiz.ai/v1` with
  model `deepseek-flash`. That is an unrelated gateway, not OpenAI. Turning
  moderation on with `OPENAI_API_KEY` set would send that key, and every
  user comment, there. The database and request-schema defaults say
  `api.openai.com`, so the three defaults disagree.
- `backend/app/modules/ops/flow_router.py:278-284, 1826-1833` — an admin can
  set `base_url` to any `http://` or `https://` address while keeping the
  stored key, which then goes to that address.
- `flow_router.py:1874-1894` — `POST /admin/v1/moderation/test` is open to
  every staff role and returns part of the upstream response: a limited
  server-side request tool once the address points inward.
- Without `MODERATION_KEY_SECRET` the stored key is only obfuscated
  (see CFG-1).

Impact: leak of a paid API key and of user-written content to a party we
have no agreement with — also a GDPR problem.

Proposed fix: remove the hard-coded default (moderation stays off until a
base URL is set explicitly), allow only HTTPS hosts from an allowlist,
require the key again when the address changes, admin-only test endpoint.

### MEDIA-3 — Region allowlist trusts the client (Medium)

- `backend/app/modules/public_flow.py:84-87` — `country` is an optional field
  in the request body.
- `playback/service.py:143-146` — the allowlist is applied only
  `if drama.country_allowlist and country`.

Impact: omitting the field bypasses territorial licensing. Relevant as soon
as licensed titles have territory limits.

Proposed fix: take the country from the CDN/edge header of a trusted proxy;
treat "unknown" as blocked when an allowlist exists.

### MEDIA-4 — Subtitles of locked episodes likely unprotected (Medium, not confirmed)

- `flow_router.py:1168` — subtitles are stored at `subs/{episode id}/sub.ext`;
  episode ids are sequential and public.
- They are served from the same image CDN host as covers, which are plain
  unsigned URLs, so token protection cannot be on for that host.

Impact: full dialogue of paid episodes at guessable addresses. Depends on
the Bunny zone configuration, which could not be checked.

Proposed fix: a separate token-protected zone for subtitles, or an
unguessable path.

### MEDIA-5 — Prompt injection against comment moderation (Medium)

- `moderation.py:205-211` — the comment is placed verbatim between
  `<comment>` tags; a comment containing `</comment>` plus instructions or a
  fake JSON answer is not escaped.
- The verdict and the confidence score both come from the model, and an
  "allow" above the threshold publishes the comment without a human.

Proposed fix: escape the delimiter (or pass the text JSON-encoded) and never
auto-approve comments containing links or markup. Needed in any case for the
DSA reporting flow in M5.

### MEDIA-6 — Counters and prices (Medium)

- `public_flow.py:159-174` — `/v1/playback/start|progress|complete` need no
  login, check nothing and are not rate-limited; each `start` increments the
  public play count, which feeds ranking and supplier statistics. Supplier
  payouts are **not** affected (they come from orders).
- `backend/app/modules/ops/router.py:956-985` — the `ops` role can change
  `coin_price_per_episode` and `free_episode_count` on any title, and no
  audit row is written, although price changes are meant to be admin-only.

Proposed fix: accept playback events only for an episode the caller was just
authorised to play, with per-device limits; move pricing fields to an
admin-only, audited endpoint.

### MEDIA-7 — Smaller items (Low)

- The `finance` role, described as read-only, can confirm settlements and
  mark them paid; every staff role can read orders, the ledger and user
  emails. The role matrix needs a decision.
- Several admin writes leave no audit row: comment moderation, episode
  publish/unpublish, legal pages, banners, cover and subtitle upload.
- Anonymous requests can add unlimited audit rows (bad callback signatures;
  `GET /v1/config?locale=zh`).
- Profile fields have no length or URL-scheme checks (`avatar_url` may be
  `javascript:`); comment text is stored unescaped, so the clients must
  escape — **client rendering not audited**.
- Comment cooldown is check-then-insert and can be raced; some oversized or
  malformed inputs return HTTP 500 instead of 422.
- Bunny error text (upstream URL, library id) is returned to suppliers.
- Upload size and type limits are declared by the client, not enforced by
  the server; replaced videos are never deleted from Bunny.
- `BUNNY_MODE` defaults to `fake` and nothing stops a production start in
  fake mode or with the built-in token keys (`playback/service.py:57-62`).

### What is already right

- Entitlement before signing; separate keys for image and video tokens;
  constant-time comparisons everywhere.
- Ownership checks on every partner route (other tenants' rows return 404);
  comment deletion, orders, history and favourites are scoped to the caller.
- Cover uploads are checked by magic bytes, limited to 5 MB, stored under a
  server-built path; no server-side fetching of user-supplied URLs.
- Review decisions use a conditional update, so two reviewers cannot both
  decide; the browser never receives the Bunny API key, only a one-hour
  signature for a single video.

---

## 4. Dependencies and secrets

### CFG-1 — Secrets with public fallback values (Medium)


- `backend/app/modules/content/upload_service.py:29` —
  `BUNNY_CALLBACK_SECRET` falls back to `"local-dev-callback"`. It signs
  `POST /v1/bunny/callback`, which marks uploads finished or failed.
- `backend/app/modules/recommend/service.py:130` — `FEED_CURSOR_KEY` falls
  back to `"local-feed-cursor"` (low impact: forgeable feed cursors).
- `backend/app/modules/playback/service.py:57-62` — the playback and image
  token keys fall back to `"local-playback-token"` / `"local-image-token"`.
- `backend/app/modules/social/moderation.py:96-102` — without
  `MODERATION_KEY_SECRET` the stored moderation API key is only obfuscated
  with a key derived from the database URL.

Proposed fix: refuse to start outside `APP_ENV=local` when any of these is
unset, as the payment secrets already do.

### Dependencies

- Python: `pip-audit` reports **no known vulnerabilities** in the versions
  that install today. But `requirements.txt` only sets lower bounds (`>=`), so
  every build may pull different versions (Medium for reproducibility, not a
  vulnerability). Proposed: pin with a lock file and let CI run `pip-audit`.
- npm, shipped to users: `react-router` / `react-router-dom` in the admin
  console, 2 moderate advisories (open redirect via backslash; fix available).
- npm, build and test tooling only (not shipped): `vite` <= 6.4.3 (high, dev
  server issues) and `esbuild` in all three clients; `puppeteer-core` and its
  chain in `web` (high; used by an acceptance script). Proposed: upgrade Vite,
  drop or upgrade Puppeteer, add `npm audit --omit=dev` to CI.

### Secrets in the repository

- A search of all 275 commits for Stripe, AWS, Google and GitHub key formats
  and private keys found only test placeholders (`sk_test_unit`,
  `whsec_test_secret`).
- The upstream Google OAuth client id (public by design) and a personal
  contact email were removed in M0.
- The default admin password `admin-1234` existed in early upstream history;
  the current seed generates a random one. It is still prefilled in the admin
  login form in development builds only (`admin/src/pages/Login.tsx:9-11`)
  and will not match a freshly seeded account (Info).

---

## 5. Clients and deployment

### CFG-2 — Mobile transport and token storage (Medium)

- `app/android/app/src/main/AndroidManifest.xml:4` —
  `android:usesCleartextTraffic="true"` allows plain HTTP in release builds.
- `app/lib/api.dart:7` — the API base defaults to `http://127.0.0.1:18110`; a
  release build made without `--dart-define=API_BASE=https://…` talks HTTP.
- `app/lib/session.dart` — the session token is kept in `SharedPreferences`
  (unencrypted); the H5 and admin clients keep theirs in `localStorage`.

Proposed fix: cleartext only in debug builds; fail the release build without
an HTTPS API base; move the mobile token to the platform keystore
(`flutter_secure_storage`). For the web clients, `localStorage` is acceptable
given bearer tokens, provided AUTH-2 (revocation) is fixed and a
Content-Security-Policy is added at deployment.

### Smaller items (Low / Info)

- `/health` is unauthenticated and returns exact PostgreSQL and Redis
  versions; `/docs` and `/openapi.json` are served by default. The M0 nginx
  config does not proxy them, so they are reachable only if the API port is
  exposed directly. Proposed: disable docs and trim `/health` outside local.
- The first admin password is printed to the `migrate` container log and
  stays in Docker's log history. Proposed: set `SEED_ADMIN_PASSWORD` from a
  secret in production and rotate after first login.
- The API trusts no proxy headers; once behind a load balancer, per-IP limits
  need explicit trusted-proxy configuration.
- No security headers (HSTS, CSP, `X-Content-Type-Options`) are set by the
  API or the nginx config; add them with the production setup in M6.
- `docker-compose.yml` uses a fixed local password for PostgreSQL and Redis
  and binds every port to `127.0.0.1`; fine for development, not a production
  configuration.

---

## Proposed order of fixes

1. **Before any public test:** AUTH-1, AUTH-2, AUTH-3, PAY-2 (disable the ad
   reward endpoint, validate completions), CFG-1, CFG-2,
   MEDIA-1, MEDIA-2, and confirm Bunny token authentication is on.
2. **Before taking money:** PAY-1, PAY-3, PAY-5, PAY-6, PAY-7, AUTH-5,
   AUTH-6, pinned dependencies, MEDIA-3, MEDIA-4, MEDIA-6.
3. **Hardening:** AUTH-4, AUTH-7, PAY-4, PAY-8, MEDIA-5, MEDIA-7 and the
   remaining Low items.

Each group would be its own pull request with tests, after approval.
