# Security Audit Report — DIABLO GLORY FREE FIRE GLORY SYSTEM

## Findings & Remediations

1. **Unauthenticated Operational APIs (CRITICAL — Fixed)**
   - *Before:* `/api/stats`, `/api/state`, `/api/progress`, `/api/logs/clear`, `/api/create_team`, `/api/account/*`, `/api/teams`, `/api/team/action`, `/api/team/delete`, `/api/clan/info`, and `/api/clan/reset_baseline` lacked session checks.
   - *After:* All operational endpoints require valid authenticated sessions (`_require_auth`), privileged endpoints (`/api/logs/clear`, `/api/account/add`, `/api/account/delete`, `/api/account/pause_all`, `/api/admin/*`) require `is_admin` (`_require_admin`, HTTP 403), and squad actions/deletes enforce `owner_username` ownership for non-admin users.

2. **Hardcoded Credentials & Secrets (HIGH — Fixed)**
   - *Before:* `app.py` contained a hardcoded fallback `ADMIN_PASSWORD` and hardcoded `_LICENSE_SECRET`, and `login.html` prefilled `@diablo`.
   - *After:* Configuration is read from environment variables (`.env.example` provided). If `ADMIN_PASSWORD` is unset, a random startup password is generated once per boot and never exposed in HTTP responses or frontend code. License signing keys are read from `DIABLO_LICENSE_SECRET` or stored locally in `.license_secret` (`0o600`).

3. **Weak Password Hashing (HIGH — Fixed)**
   - *Before:* Unsalted `hashlib.sha256` was used for user passwords.
   - *After:* `security_utils.hash_password` uses PBKDF2-HMAC-SHA256 (200,000 iterations, 16-byte random salt) with constant-time comparison and automatic transparent migration of legacy SHA-256 hashes on login.

4. **Missing Login Rate Limiting (MEDIUM — Fixed)**
   - *After:* Sliding-window `RateLimiter` (8 failed attempts / 300s -> HTTP 429 with `Retry-After`) protects `/api/auth/login`, `/api/admin/login`, and `/api/auth/register`.

5. **Session, CSRF & HTTP Header Hardening (MEDIUM — Fixed)**
   - *After:* Sessions enforce server-side TTL expiration (`expires_at`), `HttpOnly`, `SameSite=Lax`, and optional `Secure` cookie flag (`DIABLO_FORCE_SECURE_COOKIE=1`). `security_middleware` validates browser `Origin`/`Referer` headers on state-changing `/api/*` POST requests and sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Cache-Control: no-store`.

6. **Input Validation & Safe Error Handling (MEDIUM — Fixed)**
   - *After:* `validate_username`, `validate_clan_id`, `validate_uid`, and `validate_region` validate inputs before processing. Error responses avoid leaking tracebacks or secrets.
