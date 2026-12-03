# Security

StrideBR is developed with the assumption that the source code is public. Security must not depend on hiding routes, SQL, role names, feature flags, or application structure.

Production secrets belong in environment variables and must never be committed to Git. This includes database credentials, mail credentials, API keys and private tokens.

The reviewed runtime floors are PHP 8.4.27 and PHP 8.5.12 (PHP2Shell response).
The pinned deployment recommendation is PHP 8.4.28; the minimum security floor
remains separate from this patch recommendation. PHP 8.5 migration is deferred.
Docker builds and container startup run `php scripts/runtime_security_check.php`;
unreviewed branches, older patches and enabled session upload progress are rejected.
Always rebuild with `docker compose build --pull app` for security base updates,
then verify the actual running container separately. A successful build does not
patch an existing container. See [the 2026 baseline](docs/SECURITY_BASELINE_2026.md)
for evidence, limitations, deployment checks and outstanding production work.

PHP Session Upload Progress is disabled; ordinary uploads remain supported.
Activity XML imports reject malformed XML and DTD/entity declarations and use
`LIBXML_NONET`. Apache denies executable upload extensions, including double
extensions, independently of uploads `.htaccess`. Camera access is allowed only
on `/user/atividades.php`, where the share camera is offered; microphone stays
disabled and geolocation remains self-only.

HSTS and HTTPS redirection belong to the TLS edge. They must be verified against
the live origin: the passive check on 2026-11-10 found HTTPS redirection but no
HSTS header. This is an outstanding infrastructure requirement, not a verified
production guarantee. Do not add includeSubDomains/preload without an inventory.

State-changing requests use CSRF tokens. Database input must use prepared statements with bound parameters. Authorization is enforced on the server for every administrative action; hiding a button in the interface is never considered authorization.

Administrative roles follow `user < moderator < admin < owner`. Admins cannot manage peer or higher roles, and destructive account deletion is restricted to the owner. Blocking a user increments their session version so old sessions are invalidated on subsequent authenticated database requests.

Password reset and email verification tokens are random, single-use, time-limited and stored only as SHA-256 hashes. Passwords use PHP `password_hash()` / `password_verify()`, prefer Argon2id when available and are limited to 128 characters at application boundaries.

Security-relevant administrative actions are written to `admin_audit_log`.

If a vulnerability is found, report it privately to the project owner instead of testing it against other users' data.


Authentication, signup, password recovery, verification resend and authenticated feedback use persistent throttling stored in PostgreSQL. The application trusts forwarded headers only when REMOTE_ADDR matches STRIDEBR_TRUSTED_PROXIES. X-Forwarded-For is traversed right-to-left, removing trusted proxy hops; malformed chains fall back to REMOTE_ADDR. Without X-Forwarded-For, a validated X-Real-IP may be used from the trusted proxy. HTTPS forwarding uses the same trust boundary. A successful login clears the account/e-mail bucket but does not reset the global IP failure bucket.

Production-generated authentication links require an explicit HTTPS `STRIDEBR_APP_URL`; the application must not trust the incoming Host header for reset or verification links in production. Production HTTPS redirection and HSTS must be configured and verified at the TLS edge; local validation does not verify that operational configuration.

Trainer mode is a product capability, not an administrative role. Trainer-athlete access requires an accepted relationship and athlete-controlled permissions. A trainer cannot use that relationship to modify the athlete account, credentials, privacy settings or platform role.

GPS Web recordings are persisted locally in IndexedDB while in progress so a network failure does not destroy the session. Server save requests still require an authenticated session and CSRF validation, validate coordinate ranges and payload limits, and use a per-recording unique key to make retries idempotent. Browser GPS is treated as user-provided measurement data: the UI exposes its uncertainty and lets the owner review the final metrics instead of presenting Web geolocation as authoritative.

Web “Keep me signed in” authorization uses random per-device cookies and hashed
secrets in PostgreSQL, independent of temporary PHP session files. Defaults are
90 days of inactivity and 365 days absolute, configurable server-side. Tokens
rotate periodically with a bounded 60-second previous-token grace for concurrent
requests. HTTPS uses a Secure, HttpOnly, SameSite=Lax `__Host-` cookie; HTTP is
supported only in development. Logout, device revocation, password changes and
account/session-version invalidation prevent restoration. Native API tokens are
unchanged. See [the web reliability report](docs/WEB_MOBILE_RELIABILITY_V1.md)
for migration, validation and device-testing limitations.

Persistent device validity is checked against PostgreSQL on every web request;
only the last-use write is throttled (default 300 seconds). Due renewal, rotation
and replay handling recheck under a row lock. Session guard errors distinguish
JSON consumers from HTML navigation and mandatory legal acceptance. Session
restoration reuses the request PDO connection. Maintenance is explicit CLI with
dry-run by default; see [Session/API Reliability V1](docs/SESSION_API_RELIABILITY_V1.md)
for retention, measurements and deployment checks.

## Google OAuth credentials

- Keep `GOOGLE_OAUTH_CLIENT_SECRET` only in the server environment; never commit it to the repository or expose it to browser JavaScript.
- Keep `GOOGLE_OAUTH_ENABLED=0` whenever Google sign-in should be unavailable; disabling the feature hides the entry point and blocks the OAuth flow server-side without deleting credentials.
- Register the production callback URL exactly as `/auth/google-callback.php` on the HTTPS application origin.
- The login flow validates a session-bound OAuth `state` value before exchanging the authorization code.
- StrideBR requests only `openid email profile` for sign-in and does not persist Google access or refresh tokens.
