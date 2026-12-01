# StrideBR Web Mobile Refinement & Reliability V1

Local review: 2026-12-01. Scope: `/srv/http/stridebr` only.

**PARTIAL VALIDATION — EXPLICIT PENDING ITEMS.** Local software evidence is
recorded below; physical-device keyboard/background GPS, installed PWA and live
OAuth-provider validation remain pending. No commit, push or production deploy.

## A. Baseline

| Item | Before | Local result |
| --- | --- | --- |
| Branch / HEAD | `main` / `552afb3631a64083585c316f1d6712b239e16544` | HEAD unchanged |
| Working tree | Clean | Changes listed in O/P; no discarded work |
| Migrations | 32 | 34; two incremental migrations |
| PHP host | 8.5.12 | Unchanged |
| PHP app | 8.4.27 | 8.4.28 |
| Composer | 2.11.1 | Lock/dependencies unchanged |
| Docker | Local Compose available; app/PostgreSQL healthy | Build, health and runtime checks below |

The real tree took precedence over the ZIP. Existing authentication, session
versioning, CSRF, menu primitive, Apache/XML/upload hardening and native API
contracts were evolved rather than replaced. Official migration scripts were
used; shell aliases were not assumed available.

## B. Activity mobile audit

| Owner / component | Previous behavior and cause | Result / evidence |
| --- | --- | --- |
| `atividades.css`: editor context/metrics grids | Broad mobile rule collapsed unrelated fields; later `ui-refresh.css` metric rules overrode component ownership | Named editor container determines layout; suitable fields use two columns, duration stays wide; long selectors remain wide |
| Shared clock and auxiliary actions | Stretching grid track made “Agora” 240×30 at 390 px | Content-sized track, 44×44 control; edit/create share rule |
| Unit actions / footer | Responsive stretching stacked short actions unnecessarily | Content-sized buttons, wrapping related groups, 44 px minimum height |
| Close / precision toggles | Small touch area | Minimum 44×44 without shrinking typography |
| Editor viewport | Focus correction only partly handled footer/viewport changes | Small extracted shared module follows visualViewport and keeps focused field above footer; correction expires so scrolling remains free |

Verified widths: 320, 360, 375, 390, 430, 560, 620, 760, 768, 920, 1366 px.
At 320 px date/time may stack; fields only pair when their usable width permits.
No global layout redesign or second menu system was introduced. Obsolete
responsive overrides were removed from `ui-refresh.css` rather than appended.

## C. Button density

PASS: auxiliary actions are content-sized; related footer/actions share a line
when they fit and wrap otherwise. Geometry tests check actual rectangles,
containment, overlap, grouped rows and 44 px touch height. The precision and close
controls also retain 44 px targets. Font sizes were not reduced to fit labels.

## D. Activity registration

| Group | Local browser result |
| --- | --- |
| Sport / model | PASS: running, walking, cycling, strength and athletics models |
| Date / time | PASS: paired when space permits, narrow fallback |
| Metrics / duration | PASS: scalar grid plus full-row precision control |
| Segments / dynamic controls | PASS: add/remove and geometry |
| Route | PASS: existing route-subview suite, route/no-route models |
| Effort / notes | PASS: visible sections, filled save |
| Equipment / competition | PASS: created fixture choices, selected and saved; competition link checked in PostgreSQL |
| Visibility / save/cancel | PASS: filled form submits through real endpoint; grouped geometry |
| Virtual keyboard | PASS for reduced Chromium viewport/focus simulation; NOT VERIFIED on native Android/iOS |

Tests use disposable users and their own activities/equipment/competitions.
Cleanup deletes only those fixtures. No personal user data is used or edited.

## E. Activity editing

PASS for shared density, PT/EN, themes and all tested widths. Create and embedded
edit use the same viewport helper and CSS owner. Existing editor parity suite
passes 89 assertions. Native keyboard parity still requires device testing.

## F. Persistent login

| Contract | Result |
| --- | --- |
| Inactivity / absolute deadline | 90 / 365 days by default; server-enforced and configurable |
| Storage | Random selector + secret in HttpOnly cookie; only SHA-256 secret hashes in PostgreSQL; no localStorage |
| Cookie | HTTPS Secure `__Host-stridebr_device`, Path=/, no Domain, SameSite=Lax; separate HTTP cookie only in development |
| Browser expiry | Absolute deadline; sliding inactivity remains authoritative on server |
| Rotation | Every 24 h by default; SELECT FOR UPDATE; previous token tolerated for 60 s without overwriting newer cookie |
| Replay | Recognized previous secret after grace revokes device; arbitrary tampered secrets rejected |
| Restore / CSRF | Full existing auth initialization, regenerated PHP ID and fresh CSRF; old CSRF rejected |
| Tabs / concurrency | Six concurrent restore requests and previous-token rotation grace tested |
| Logout / others / individual session | Tested; session-to-device binding preserves revocation across older PHP session IDs |
| Disable / password / version | Tested; old tokens cannot restore |
| Temporary session loss | Cookie-only restore tested; real app recreation check documented in M |
| Account security UI | Existing sessions UI reused with persistent status; no duplicate device-management page |
| Sensitive actions | Existing password/verification checks retained; restored session is not marked as recent credential authentication |
| Native API | `api_sessoes`, access/refresh contracts preserved; full regression gate |
| OAuth | Remember choice carried through Google state flow and email verification; live Google exchange NOT VERIFIED |

Configuration: `STRIDEBR_WEB_LOGIN_IDLE_DAYS`,
`STRIDEBR_WEB_LOGIN_ABSOLUTE_DAYS`, `STRIDEBR_WEB_LOGIN_ROTATION_SECONDS`.
Cookies still depend on browser storage retention; this Brave build caps the
stored cookie at 180 days even when the server requests 365. Active periodic
rotation refreshes that browser deadline within the unchanged server absolute
limit. Clearing site data or browser privacy eviction requires login. A lost rotation response beyond grace can also
require reauthentication. No infinite session guarantee is made.

## G. PHP maintenance

Base changed from `php:8.4.27-apache` to `php:8.4.28-apache`.
PHP's [official 8.4.28 announcement](https://www.php.net/releases/8_4_28.php)
identifies the November 19 security release. Minimum reviewed runtime remains
8.4.27 (8.5.12 for that branch); recommendation and security floor are separate.
PHP 8.5/8.6 migration is deferred. Build-time and startup gates remain enabled;
session upload progress stays Off. No floating PHP tag was introduced.

Composer strict validation and both locked audits PASS; no advisories reported.
`composer outdated --direct` reports PHPMailer 7.1.1 → 7.3.0; no indiscriminate
update was performed. This outdated result alone is not a vulnerability finding.

## H. Calendar

The failing assertion demanded `overflow-y:auto` although current week/month
layout scrolls the document vertically and contains horizontal mobile scrolling.
No calendar CSS or recurrence domain was changed to satisfy that assertion.
The test now verifies functional containment and actual document scrolling under
forced content, including 320 px. The desktop month fixture needed enough rows
to genuinely exceed viewport height. Result: 63 checks, 39 screenshots PASS.

## I. GPS / PWA

PASS: real authenticated GPS page with simulated positions, IndexedDB points,
offline finish, PHP-cookie loss, reconnect → 401, login in another tab, refreshed
CSRF and successful PostgreSQL save. Replaying the same request returns the same
activity ID with reuse flagged. No duplicate activity. A different logged-in
account cannot submit the previous page's recording.

New `/api/web-session.php` is authenticated, no-store and returns current user
identity plus CSRF. GPS performs this check before synchronization. Failure keeps
the local recording. The worker cache version advances to v4 and static refresh
uses network revalidation; authenticated navigation/API responses stay uncached.
Real worker cache/offline checks and simulated standalone display modes pass.

Only the recorder preserves recoverable data offline; general authenticated
navigation needs connectivity. Screen lock, OS suspension, battery, lost hardware
GPS, installed standalone switching and native permission dialogs are NOT
VERIFIED. Browser background recording continuity is not guaranteed.

## J. Internationalization

Participant status/actions, invitation attribution, activity detail headings and
intensity/sensation/heart-rate labels use existing dictionaries. Detail and
activity display numbers use the selected locale rather than hardcoded pt-BR.
Canonical normalization remains unchanged. PT/EN forms pass geometry and filled
save checks, including longer English labels.

## K. Performance

One current-tree Chromium sample at 390×844, CPU ×4, latency 150 ms and download
200,000 B/s with service worker blocked: script execution 4.203 s, layout 1.141 s,
task duration 14.179 s, 27 long tasks (maximum 2,140 ms), CLS 0.327. Resource
transfer total was 367,856 bytes, excluding the navigation response (148,015
bytes). Raw evidence: `/tmp/stridebr-mobile-performance.json`.

This is a single throttled diagnostic sample, not a controlled before/after or
INP measurement. Long tasks and layout shift remain follow-up performance work;
no speed improvement claim is supported. Only the shared viewport component was
extracted; no framework or broad modularization was added.

## L. Browser evidence

Browser: `/usr/bin/brave` via Playwright Chromium. Selection supports
`BROWSER_EXECUTABLE`, installed Chromium/Chrome/Brave and managed Playwright.

Screenshots and geometry: `/tmp/stridebr-mobile-density-v1/`.
Before image `before-390.png` uses HEAD CSS against current DOM (CSS comparison,
not a clean-HEAD application performance run). Representative actual forms:
`new-320-dark-en-top.png`, `new-390-light-pt-BR-metrics.png`,
`edit-430-light-en-footer.png`; variants include units and filled saves.
Calendar/new-workout screenshots come from controlled CSS/markup fixtures;
authenticated Cronogramas/Agenda routes also receive smoke coverage.

## M. Tests

| Suite | Executed result |
| --- | --- |
| Persistent login domain | PASS, 17 assertions within full gate |
| Persistent login static | PASS, 8 checks |
| Persistent login browser / actual app recreation | PASS, 44 assertions, including fresh CSRF and forged Authorization rejection |
| Mobile density, 11 width shards | PASS, 2,437 geometry/interaction assertions across those runs |
| Populated-form/dynamic rerun | PASS, 51 assertions, real save in both locales |
| Mobile save / reduced viewport | PASS, 96 assertions |
| History/detail | PASS, 55 assertions |
| Duration precision | PASS, 37 assertions |
| Create/edit parity | PASS, 89 assertions |
| Route subview | PASS, 273 assertions, seven viewports |
| Calendar mobile/PWA | PASS, 63 checks, 39 screenshots |
| Deploy/worker cache | PASS |
| PWA display mode | PASS, 12 assertions |
| Live security desktop/mobile | PASS; no uncaught JS or unexplained HTTP 5xx in exercised flow |
| Pacer/Coach/tools/workout and exercise libraries | PASS, 20 authenticated route/theme/viewport combinations; no global overflow, uncaught JS or HTTP errors |
| GPS | PASS, 12 synthetic assertions plus actual server recovery/idempotency scenario |

The route summary gain assertion also failed with clean HEAD CSS/JS: the gain
was calculated but omitted from the summary text. The display now includes its
localized gain; the regression assertion remains meaningful. Intermediate test
failures were corrected and rerun; only successful final runs above are counted.

Required final logs live under `/tmp/stridebr-mobile-*`. They are local evidence,
not permanent repository fixtures or screenshots committed into source.

## N. Gates

`git diff --check`, Composer strict/audits and full static: PASS.
PostgreSQL full gate: 42 passed, 0 failed, 1,584 assertions; 34 migrations.
Persistent browser after the final build: 44 assertions PASS, including actual
`--no-deps --force-recreate app`, preserved browser cookie, PostgreSQL-backed
restoration and replaced CSRF. Build/startup runtime checks PASS on PHP 8.4.28;
`session.upload_progress.enabled` returns `'0'`; app healthy and health body `OK`.
Final image: `sha256:9ea4830acbdfdc0f475f5eb86d558e68917473f73941d4629524c0d6ec05d1bb`.
Isolated read-only image check PASS: headers/cookie policy, TRACE disabled,
seven executable/double-extension upload names denied, normal 3 MiB upload.
The full gate was rerun after removing the Authorization-header exemption from
web device checks; an arbitrary header cannot bypass that authorization gate.

## O. Files changed

Runtime/config: Dockerfile, `.env.example`; auth/session: app/auth/pg_config,
new persistent helper, login/loginform/testlogin, verification, Google flow and
existing account security UI. UI: activity CSS plus conflicting refresh rules,
activity create/edit includes, detail/activities JS and shared viewport module.
GPS/PWA: recorder JS/page, new session endpoint and worker version.
Localization: both dictionaries and existing i18n helper.
Tests: persistent domain/static/browser, density/fixture/browser discovery,
required existing browser suites and affected static migration/worker checks.
Maintenance: safe snapshot script and security/reliability documentation.

## P. Diff stat

Final tree: 43 modified tracked files and 13 new files (56 paths total). No generated
screenshots, local logs, archives, credentials, vendor tree or database dump is
added to source. `scripts/snapshot_code.py` creates an exclusive-write tar.gz
from eligible source paths, excludes secrets/data/dependencies and preserves
Unix executable modes. Test export `/tmp/stridebr-mobile-code-review.tar.gz`
passed exclusion and executable-mode assertions. Final export command:

```sh
python3 scripts/snapshot_code.py --output /tmp/stridebr-mobile-final-code.tar.gz
```

## Q. Migrations / local update

New incremental files:

- `20261201_persistent_web_login_v1.sql`: per-device hashed authorization.
- `20261201_z_web_login_session_binding_v1.sql`: nullable session/device FK and index.

Applied locally, no destructive table recreation. Apply migrations before serving
new code. The official full gate may safely recreate local PostgreSQL when its
image changes; existing volume/data remain intact. No volume was removed.

```sh
docker compose run --rm migrate sh ./scripts/migrate_product.sh apply
docker compose build --pull app
docker compose up -d --no-deps --force-recreate app
docker compose exec -T app php -v
docker compose exec -T app php scripts/runtime_security_check.php
curl -fsS http://localhost:8080/health.php
```

Tests: `TERM=xterm ./scripts/test_static.sh`, then
`STRIDEBR_TEST_DB_NAME=stridebr_alpha_integration_test TERM=xterm ./scripts/test_all.sh`.
Browser suites require Playwright and a selected installed/managed browser.

## R. Deferred / production follow-up

- Production/Dokploy: manual redeploy; verify actual PHP, runtime gate and upload
  progress Off; HTTPS redirect and TLS-edge HSTS; login/Activity/Training smoke.
- Production logs: NOT VERIFIED — PRODUCTION LOG ACCESS REQUIRED. Review the
  vulnerable-runtime exposure window through patched deployment, plus retained
  preceding logs where available. No production compromise conclusion is made.
- Native mobile: unchanged; real Android/iOS keyboard, background GPS, permission
  denial/recovery and installed-PWA interaction require physical-device checks.
- Major UX redesign, future Workout Builder features, PHP 8.5 compatibility and
  deeper performance work remain separate rounds.
- Secondary-page geometry audit is not exhaustive: authenticated page smoke does
  not prove every Pacer/Coach/Builder/Session action or overlay interaction.

Production PHP: NOT VERIFIED AFTER DEPLOY. HSTS: PENDING TLS EDGE CONFIGURATION.

## Changed paths

```text
.env.example
Dockerfile
SECURITY.md
docs/SECURITY_BASELINE_2026.md
docs/WEB_MOBILE_RELIABILITY_V1.md
public/api/web-session.php
public/assets/css/atividades.css
public/assets/css/loginsignup.css
public/assets/css/ui-refresh.css
public/assets/js/activity-detail-v3.js
public/assets/js/activity-form-viewport.js
public/assets/js/atividades.js
public/assets/js/gps-recorder.js
public/assets/js/loginform.js
public/auth/google-callback.php
public/auth/google.php
public/login.php
public/sw.js
public/user/account.php
public/user/atividades.php
public/user/editatividade.php
public/user/gravar-atividade.php
public/verify-email.php
scripts/snapshot_code.py
scripts/test_static.sh
scripts/tests/browser_activity_duration_ms.py
scripts/tests/browser_activity_editor_parity.py
scripts/tests/browser_activity_history_detail.py
scripts/tests/browser_activity_mobile_density_v1.py
scripts/tests/browser_activity_mobile_save.py
scripts/tests/browser_activity_route_subview.py
scripts/tests/browser_deploy_pwa.py
scripts/tests/browser_gps_robustness.py
scripts/tests/browser_persistent_login_v1.py
scripts/tests/browser_pwa_display_mode.py
scripts/tests/browser_schedule_mobile_pwa.py
scripts/tests/browser_security_baseline_live_2026.py
scripts/tests/browser_support.py
scripts/tests/mobile_reliability_fixture.py
scripts/tests/run.php
scripts/tests/test_persistent_login_v1.php
scripts/tests/test_persistent_login_v1_static.php
scripts/tests/test_production_theme_migrations_static.php
scripts/tests/test_pwa_foundation_static.php
scripts/tests/test_radius_system_static.php
scripts/tests/test_web1_robustness_static.php
src/config/pg_config.php
src/database/migrations/20261201_persistent_web_login_v1.sql
src/database/migrations/20261201_z_web_login_session_binding_v1.sql
src/function/testlogin.php
src/i18n/en.php
src/i18n/pt-BR.php
src/includes/app.php
src/includes/auth.php
src/includes/i18n.php
src/includes/persistent_login.php
```
