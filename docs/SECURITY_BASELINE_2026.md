# StrideBR Core — Stability & Security Baseline 2026

Audit date: 2026-11-11 America/Sao_Paulo. Scope: `/srv/http/stridebr` only.
Evidence-based review targeting applicable ASVS 5.0 Level 2 controls; not certification.

**LOCAL VALIDATION COMPLETE — PRODUCTION OPERATIONAL PENDING.**
Code and local runtime are assessed separately from production operations.
No commit, push, production deployment, schema migration or redesign performed.

Historical report: the statements and measurements below describe the November
finalization. The December web refinement pins the deployment image to
`php:8.4.28-apache`, retains the reviewed 8.4.27 minimum security floor, and adds
two persistent-login migrations. See [the current local report](WEB_MOBILE_RELIABILITY_V1.md).
Production redeploy, TLS-edge HSTS and production log review remain operational
follow-ups, not locally verified production guarantees.

## A. Baseline

| Item | Observed evidence |
| --- | --- |
| Branch / HEAD | `main`, `4a269d611b23bd4b75c0b4ef36342ff9d273b43a` |
| Initial working tree | Finalization started dirty: 19 tracked modifications and 9 untracked files, all preserved; diff check passed |
| Migrations | 32 applied, none pending; official `migrate_product.sh status` through Compose (`sbcmigrationstatus` unavailable) |
| Host PHP | 8.5.12 CLI, `/etc/php/php.ini` |
| Container before finalization | 8.4.24, created 2026-09-11; image `d06922a7d6b57c2cb635dabb5576f944e6444e055a06cb66ff2e273ee521e936` |
| Apache | `php_module` + `mpm_prefork_module`; highest-risk SAPI per PHP advisory |
| Composer | Host 2.11.1; dependencies unchanged |
| New image | PHP 8.4.27; `c7c17ab3f3c31e872e81ec9e5666157c4b5660cefc3e20fc1b5c2c11748879fb` |

## B. Activity menu repair

Actual final CSS sets desktop preview `overflow:hidden`. Its absolutely positioned
actions menu was clipped regardless of z-index. The new small `ui-action-menu.js`
promotes the original panel to the HTML Popover top layer; browsers without that
API use a body portal. No heavy library, panel overflow change, navigation change
or visual redesign. The export submenu remains nested and expands in the same menu.

Positioning clamps to the visual viewport and flips above when necessary. Escape,
outside click, focus leaving, ancestor hiding/removal, resize and scroll are handled.
Focus returns on dismissal; no body scroll lock. Original nodes/listeners and styles
are restored. A CSS rule also fixes GPX being displayed despite its `hidden` capability flag.

Browser test without the primitive reproduced JSON hit-test failure at 1920px.
With the primitive, native and fallback paths pass at 1920×1080, 1366×768,
920×1080 and 390×844, light/dark. Actual authenticated short-preview screenshots:
`/tmp/stridebr-live-menu-{1366,390}-{light,dark}.png`. Synthetic test additionally
checks GPX capability present, export link clicks, bounds, focus and repeated dismissal.

## C. Overlay audit

| Surface | Classification / evidence |
| --- | --- |
| Activity actions/export | Clipping reproduced and fixed; browser regression |
| Global create | OK in existing browser suite: 52 assertions |
| Sport picker | OK in existing browser suite; fixed-position implementation retained |
| Share more menu | OK in existing suite: 140 assertions incl. landscape, themes/mobile |
| Header, notifications, user menu | NOT VERIFIED for every interaction; pages loaded in smoke |
| Cronograma, Agenda, Library, Progress | Page smoke only; full overlay stress NOT VERIFIED |
| Maps | Existing containment preserved; external tiles/GPS hardware NOT VERIFIED |
| Modal/sheet focus | Activity primitive tested; exhaustive global audit NOT VERIFIED |

No speculative global overlay rewrite or UX backlog work performed.

## D–F. PHP2Shell, upload progress and runtime

Historical initial audit: both CVE-2026-109618 and CVE-2026-109619: original container FAIL (8.4.24),
new image PASS for the published 8.4.27 floor. Build and startup execute a shared
version/config check. Unknown PHP branches fail closed until reviewed. Floors are
documented historical minimums, not a claim that no later advisory exists; update
this helper during security maintenance and branch upgrades.

CVE-2026-115560: existing serializer `php`; no application changes to serializer
or use of session upload progress found. Existing container progress On, new image
Off. Mitigation is independent of the PHP2Shell patch; local workers were replaced during finalization. Production worker replacement remains pending. Ordinary multipart upload tested after disabling progress.

Target remains PHP 8.4 PATCHED. PHP 8.5: host static checks ran on 8.5.12;
full 8.5 PostgreSQL/browser runtime compatibility NOT TESTED. Do not label 8.5 READY.

Primary references:

- [PHP 8.4.27](https://www.php.net/releases/8_4_27.php)
- [PHP OOM advisory](https://github.com/php/php-src/security/advisories/GHSA-w8hw-w9fx-j79w)
- [PHP stale-state advisory](https://github.com/php/php-src/security/advisories/GHSA-6wmf-4rv5-p3rp)
- [PHP supported versions](https://www.php.net/supported-versions.php)
- [CERT-EU, including upload-progress mitigation](https://cert.europa.eu/publications/security-advisories/2026-018)
- [OWASP ASVS 5](https://asvs.owasp.org/), [Top 10:2025](https://top10.owasp.org/2025/)

## G–I. Configuration, containers and dependencies

Changed ini: `session.upload_progress.enabled=0`, `session.use_trans_sid=0`,
`upload_max_filesize=25M`, `post_max_size=32M`. The old 2M/8M defaults rejected
files below the application's 25 MiB activity import limit and 4/6 MiB image limits.
No disable_functions list or allow_url_fopen change. Memory/input/execution limits
retained; CLI execution timeout 0 does not establish Apache timeout behavior.

Production read-only code retained; writable paths are uploads plus explicit
tmpfs `/tmp`, `/var/run/apache2`, `/var/lock/apache2`. Added no-new-privileges;
tested with read-only image/Apache. Non-root/cap_drop changes deferred.
Dev PostgreSQL publishes loopback only; Dokploy publishes no database port and
requires explicit DB/env values. Local development DB role is superuser (observed);
production role privileges NOT VERIFIED and must be checked before sign-off.

PHP base is explicitly `php:8.4.27-apache`; PostgreSQL/Composer tags remain mutable; `--pull` plus runtime floor prevents
stale vulnerable PHP builds but is not digest-level reproducibility. Record image
digest/build time on deploy. Health endpoint remains liveness-only, no diagnostics.

Composer strict validation initially failed for missing metadata; added project
name/description/type and GPL-3.0-only matching LICENSE. Lock refreshed with
`composer update --lock --no-install --no-scripts`; package versions unchanged.
Both full and no-dev audits report no advisories. PHPMailer 7.1.1 has 7.2.0
available; no unsolicited dependency upgrade. No GitHub Actions directory found.

## J–M. Authentication, sessions, authorization and CSRF

PARTIAL overall; tested controls below are PASS, not an exhaustive endpoint inventory.
Passwords use Argon2id when supported with secure PHP fallback; rehash helpers exist.
Login smoke verifies session ID rotation. Auth tokens use random values, expiry and
hashes at rest; persistent throttling tested by existing auth integration suite.
Recovery/email delivery and coarse enumeration timing NOT VERIFIED end-to-end.

Session policy: strict, cookie-only, HttpOnly, SameSite=Lax, Path=/, no Domain;
Secure derived from HTTPS/trusted proxy. Simulated HTTPS and local HTTP cookies
tested; public production response also showed Secure/HttpOnly/Lax/Path=/.
`__Host-` adoption DEFERRED to avoid unnecessary session-name migration/logout.
Session Guard TTL/revocation/release ordering covered by existing HTTP integration
test (forces guard due) and preserved. Removed nullable-parameter deprecation in
that test. Full long-duration interactive session stress NOT VERIFIED; forced Session Guard HTTP regression passes in the full gate.

Two-user matrix:

| Resource | Evidence |
| --- | --- |
| Activity | New domain read/edit/delete/export denial; actual HTTP read denial; owner export allowed |
| Activity route | Existing routes suite: wrong owner cannot load private route/activity |
| Schedule | New read/delete denial plus existing schedule suite |
| Workout/template/copy | Existing Training/Builder/Mobile integration suites; not every HTTP route retested |
| Equipment | New edit denial plus existing permissions deactivate denial |
| Goals | Existing typed-goals suite ownership cases |
| Coach | New unrelated-coach denial; existing trainer suite accepted/pending relationships and granular ACL |

Actual authenticated POST without CSRF to favorite endpoint returns 403.
Existing synchronizer token preserved; no global Fetch Metadata/CORS changes.
No wildcard+credentials CORS configuration found. Exhaustive GET mutation and
cookie-vs-bearer endpoint matrix remains NOT VERIFIED; do not infer universal coverage.

## N–R. Input/output, uploads, outbound calls and integrations

Output encoding PARTIAL: reviewed activity renderers use escapeHtml; server helper
uses ENT_QUOTES|ENT_SUBSTITUTE; no blanket conversion of HTML/JSON contexts.
No eval/unserialize/shell_exec/system/passthru/proc_open/popen calls found in web/src
PHP search. CLI/test subprocesses are separate. Dynamic SQL in inspected training
repair paths uses fixed table/column alternatives plus bound values. Exhaustive
SQL, dynamic include and client DOM sink analysis NOT VERIFIED.

Avatar/banner code checks MIME via finfo, dimensions, limits and generated names;
valid image form saves NOT VERIFIED. Activity import is FIT/GPX/TCX (JSON export
does not imply arbitrary JSON import). Route JSON has explicit byte/point/range
limits; schedule snapshot decoding uses depth 64. Full hostile nested JSON/resource
budget matrix remains follow-up. GPX/TCX now undergo DOM structural validation,
root check, NONET and rejection of DTD/entity/NUL; regression tests include malformed,
oversized and valid inputs. Existing stream extraction limits remain.

Isolated Apache test denies seven inert dangerous/double-extension files, including
uppercase PHTML, and confirms a normal 3 MiB multipart upload with progress Off.
Uploads protection is in Apache config with AllowOverride None; no exploit used.

Outbound HTTP: inspected elevation URL is constant, integrations URLs provider/env
configured and HTTPS validated. Integration cURL has 7s connect/20s total timeouts;
Google 5s/12s. External-events helper validates allowed hosts and disables redirects.
No production TLS-verification disable found. Exhaustive DNS/rebinding/response-size
coverage NOT VERIFIED; response limits in some helpers occur after download.

Google state is session-bound, single-use, 10-minute expiry before server-side code
exchange; identity is fetched from authenticated UserInfo, not a decoded ID token.
Nonce is generated but not used to validate an ID token; formal OIDC review deferred,
no claim of full OIDC verification. Integration tokens use AES-256-GCM storage;
COROS has PKCE S256 checks. Existing integration/provider and Strava webhook suites
provide contract coverage. No destructive provider calls; live Google, Strava,
Polar, Garmin, Suunto, COROS, Health/provider connections NOT VERIFIED.

## S. Headers and communication

Application owns CSP; Apache normalizes XFO/nosniff/Referrer/Permissions headers
with `onsuccess unset` + `always set`; PHP supplies equivalent policies outside
Apache. Embedded activity edit retains SAMEORIGIN exception. HSTS belongs to edge.
Isolated mod_php response verified one header of each type, no X-Powered-By,
Server=Apache and TRACE denied. Camera self-only on Activities, blocked elsewhere;
microphone blocked; geolocation self-only. Camera hardware and actual GPS not tested.

Public passive response: HTTP 308 to HTTPS, HTTPS 200, private no-store,
CSP/no-sniff/referrer/permissions/XFO present, Secure session cookie; **HSTS absent**.
Production still discloses Apache version; new image ServerTokens Prod/Signature Off.
No evidence this local image is deployed.

CSP retained: no unsafe-inline scripts; version-pinned Leaflet 1.9.4 dynamically
loads from unpkg in three loaders, so the origin is not removable without replacement.
SRI/vendor-local follow-up; inline styles and img-src https: retained for current
map/profile/share compatibility. COOP/CORP/COEP deliberately not added without
OAuth/map/embed compatibility work. No X-XSS-Protection legacy enablement.

## T–V. Secrets, incident review and ASVS

Tracked current tree and last 10 commits scanned for common private-key/AWS/GitHub/
Stripe patterns with filenames-only output: no matches. Only `.env.example` tracked;
`.env` history query empty. This limited pattern scan is PARTIAL, not a comprehensive
secret/entropy audit. No confirmed leaked secret or rotation requirement identified.

Compromise hunt: **NOT VERIFIED — PRODUCTION LOG ACCESS REQUIRED** for
2026-10-17 through actual patch/rebuild. Local healthy containers and a patched image
do not establish absence of compromise. If real indicators emerge, stop work,
preserve evidence, isolate and initiate incident response/secret rotation.

ASVS high-value controls: PASS for specifically exercised ownership, CSRF rejection,
session rotation/revocation, upload execution blocking and new image configuration;
PARTIAL for auth, input validation, output encoding, OAuth, cryptography, frontend/API,
data protection, logging and supply chain; old local runtime replaced during finalization; production HSTS is an operational follow-up, not a code failure. NOT VERIFIED for production roles/logs/runtime and complete
endpoint/authorization coverage. N/A only for absent functionality (e.g. application
use of PHP Session Upload Progress); no whole ASVS chapter marked N/A.

## W–Z. Functional and test evidence

Authenticated smoke: Home, Activities short preview, Cronogramas, Agenda, Library,
Progress, Settings, routes/equipment/zones; 1366×768 and 390×844, real theme cookie
asserted light/dark, no uncaught JS errors or same-origin HTTP 5xx in tested paths.
Not an exhaustive console/network/CSP/404 or all-feature interaction audit.
Share/compare/repeat/bulk/import/GPS/Finish UI and every sports variant
still need the full requested manual/browser matrix. Domain suites cover many of
these contracts independently; they do not prove all UI interactions.

New tests: runtime/config static contract, PostgreSQL security baseline, synthetic
Activity browser regression, authenticated live browser smoke, isolated Apache image
test. Existing test runner/static runner include the new PHP suites.

Gates (final execution totals recorded below):

- `git diff --check`: PASS.
- `composer validate --strict`: PASS.
- `composer audit --locked` and `--no-dev`: PASS; no advisories.
- `TERM=xterm ./scripts/test_static.sh`: PASS on host PHP 8.5.12.
- Full PostgreSQL gate: PASS — **41 passed, 0 failed, 1567 assertions** on PHP 8.4.27.
  Includes new Security Baseline 2026 and existing auth/session/trainer/provider suites.
  The first run reported a test-only implicit-nullable deprecation, subsequently fixed;
  deliberately injected Shared Activity notification failures are expected test output.
- New menu/live browser suites: PASS; existing create/sport/share suites PASS.
- Existing `browser_activity_history_detail.py`: PASS, 55 assertions. Clean HEAD archive reproduces the obsolete Compartilhar expectation failure. Fixture now includes the actual header template for Abrir detalhes; assertions prove unique header share action, visibility, enabled state, click hit testing and keyboard focus. No application redesign or relaxed assertion.
- Docker pull/build: PASS; PHP 8.4.27 verified. Isolated Apache test PASS, including
  read-only/no-new-privileges, health, headers, cookies, TRACE and uploads.

## AA–AB. Change scope

Runtime helper/checker, Docker/ini/Apache/Dokploy config; Composer metadata and lock
metadata only; Activity menu primitive/hook/GPX hidden rule; contextual camera policy;
structural XML validation and PT/EN error; focused tests/runners, one test deprecation,
SECURITY.md and this baseline. No sibling repositories, migrations or UX redesign.
Use `git diff --stat` and `git status --short` for the authoritative final file list;
untracked new test/helper files do not appear in plain diff stat until staged.

Final file inventory and diff summary are recorded in the finalization report; plain diff stat excludes untracked files.

## AC. Deferred work

SECURITY FOLLOW-UP: deploy patched image via separately authorized operation;
verify production PHP/progress and HSTS at edge; production role least privilege;
production incident hunt; exhaustive secret scan, endpoint/GET/IDOR inventory,
OIDC formal validation and CDN integrity/response size review. Adopt a documented
browser matrix and digest-pinning process. Local validation does not establish production validation.

FUNCTIONAL FOLLOW-UP: finish exhaustive action/route/device matrix and hardware
camera/GPS; real avatar/banner uploads and long interactive session stress.

UX FOLLOW-UP: the separate Core UX Simplification/Intuitiveness round, Home redesign,
navigation/Cronogramas changes and Workout Builder V3 remain deferred.

## Deployment verification checklist (not executed against production)

```sh
docker compose build --pull app
docker compose run --rm --no-deps app php scripts/runtime_security_check.php
docker compose exec -T app php -v
docker compose exec -T app php --ini
docker compose exec -T app php scripts/runtime_security_check.php
docker compose exec -T app php -r 'echo ini_get("session.serialize_handler"), PHP_EOL;'
docker compose run --rm --no-deps migrate sh ./scripts/migrate_product.sh status
docker compose exec -T app php scripts/config_check.php --database
composer validate --strict
composer audit --locked
composer audit --locked --no-dev
TERM=xterm ./scripts/test_static.sh
STRIDEBR_TEST_DB_NAME=stridebr_alpha_integration_test TERM=xterm ./scripts/test_all.sh
python scripts/tests/test_security_baseline_apache_2026.py
BROWSER_EXECUTABLE=/PATH/TO/BROWSER python scripts/tests/browser_security_baseline_2026.py
BROWSER_EXECUTABLE=/PATH/TO/BROWSER python scripts/tests/browser_security_baseline_live_2026.py
```

Use the actual production Compose project/file for production read-only checks;
Dokploy migration service command is `status`. Verify edge HTTPS redirect/HSTS,
health/readiness, one copy of headers, HTTPS cookie flags, auth/Activity/Training
smokes and image digest. The live fixture smoke above is explicitly local-only.
Do not print cookies/secrets from deployment checks. Replacing running workers is
a separate deployment step; a build alone never closes the runtime blocker.

## Local finalization — 2026-11-11

Docker base: `php:8.4.27-apache`. Minimum runtime: PHP 8.4.27.
Session upload progress: Off (`0`). PHP 8.5: Deferred compatibility target.
Host PHP 8.5.12; Composer 2.11.1. Existing container was PHP 8.4.24.
Local build with `--pull` passed (image `97bd469f104d`); only app was recreated.
Active CLI PHP 8.4.27 (built Nov 5 2026); runtime gate PASS; app healthy;
HTTP health `OK`. No volumes removed or PostgreSQL recreation requested.
`sbcmigrationstatus` unavailable; official Compose migration status: 32 applied,
none pending. NO DB CHANGE.

CODE VALIDATED: existing top-layer/body-portal action menu, contextual camera,
XML validation, Apache upload isolation and build/startup gates preserved.
Repairs: explicit PHP pin and obsolete browser fixture/assertions.
LOCAL RUNTIME VALIDATED: PHP 8.4.27, progress Off, Apache minimal Server,
no X-Powered-By, TRACE 405; CSP, XFO, nosniff, referrer, contextual permissions
and no-store present. HSTS local: N/A (HTTP).
PRODUCTION OPERATIONAL PENDING: no production checks performed this round.

Composer strict validation PASS; both locked audits PASS, zero advisories.
Outdated: PHPMailer 7.1.1 → 7.2.0, informational; no dependency update.
Static gate PASS after rerunning outside sandbox (initial subprocess EPERM).
Menu regression PASS: 16 cases, desktop/tablet/mobile, themes, native/portal,
JSON/TCX/GPX hit testing, Escape/outside dismissal, focus/keyboard/viewport.
Apache isolated suite PASS, seven executable/double extensions denied and
normal 3 MiB upload accepted. Security runtime static contract PASS (17 checks).
Artifacts/logs are temporary under `/tmp/stridebr-final-*`, not product files.

## Production deployment follow-up

Instructions only — no production actions executed.

- Redeploy via Dokploy in a separately authorized production operation.
- Verify `php -v` and the runtime security check in deployed workers.
- Verify session upload progress Off.
- Verify HTTP→HTTPS redirect.
- HSTS: **PENDING TLS EDGE / DOKPLOY CONFIGURATION** — OPERATIONAL FOLLOW-UP.
- Smoke login, Activity and Training.
- Review historical logs: **NOT VERIFIED — PRODUCTION LOG ACCESS REQUIRED**.
  Recommended window: 2026-10-17 through actual production patch/rebuild,
  including access/error, PHP, container, authentication and infrastructure logs.

No claim that production is uncompromised is supported by local validation.
Deferred: PHP 8.5 migration, production HSTS, production compromise log review,
and separate UX simplification rounds.

Final execution: full PostgreSQL gate **41 passed, 0 failed, 1567 assertions**;
32 migrations applied idempotently to the disposable test database. Security domain
suite included. Existing intentional notification-failure injection and slow-request
instrumentation are test output, not failed assertions. Full static gate PASS.
Live smoke PASS on 1366×768 and 390×844, light/dark: Home, Activities preview
and full detail, Cronogramas, Agenda, Library, Progress, Settings, routes, equipment,
zones; repeated previews retain login. No uncaught JS, detected CSP/mixed-content
messages or unexpected HTTP 5xx in exercised flows. No exhaustive hardware,
long-duration interactive workout preview or production validation claimed.
Screenshots inspected: desktop light and mobile dark show unobstructed export menu.

Finalization-specific files changed: Dockerfile; browser_activity_history_detail.py;
browser_security_baseline_live_2026.py; this document. All earlier dirty changes
preserved. SECURITY.md clarified to avoid claiming that production HSTS is already enforced.

Final live rerun also rejects unexpected same-origin 401/403 (intentional CSRF/IDOR probes excluded); PASS. Cleanup scan of new runtime/menu/security files found no temporary debug markers. No screenshots or loose fixtures added to the repository.
