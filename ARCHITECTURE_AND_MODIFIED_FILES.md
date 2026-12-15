# Architecture & Modified Files Report — DIABLO GLORY FREE FIRE GLORY SYSTEM

## 1. Source Code Architecture
- **Backend Framework:** Python 3 `asyncio` + `aiohttp.web` (`app.py`)
- **Frontend Technologies:** Vanilla HTML5 / CSS3 / ES6+ JavaScript (`templates/*.html`) with shared design system (`assets/DIABLO-ui.css`, `assets/DIABLO-fx.js`, `assets/DIABLO-mark.svg`)
- **Bot & Protocol Engine (Preserved):**
  - `br_engine.py` (encrypted/compiled runtime module, untouched)
  - `guest_generator.py` (parallel guest account generator & login payload builder)
  - Protobuf definitions & aliases: `REIFF_pb2.py`, `REITeam_pb2.py`, `StartMatch_pb2.py`, `infoClan_pb2.py`, `reqClan_pb2.py`, `thunderFF_pb2.py`, `JXE_X.py`, `JXE_XT.py`, `message_ids.py`
- **Persistence:** Local JSON files (`users.json`, `coupons.json`, `notices.json`, `glory.json`, `clan_history.json`, `token_cache.json`, `licenses.json`, `license_audit.json`, `teams/group_<id>.json`)
- **Security & Licensing Modules (Added):**
  - `security_utils.py` (PBKDF2-HMAC-SHA256 hashing, sliding-window rate limiter, input validation, CSRF origin check, security headers)
  - `license_manager.py` (local server-side HMAC-SHA256 license generation, validation, activation/deactivation, revocation, audit logging)

## 2. Modified, Added, and Removed Files
### Modified
- `app.py` — Replaced hardcoded secrets/passwords with environment-driven config, added PBKDF2 auth, rate limiting, CSRF/security headers middleware, RBAC across all endpoints, team ownership checks, local License Manager APIs, fixed `make_license` CLI, and updated startup banner.
- `guest_generator.py` — Updated generated nickname prefix from `TOM_TxP_` to `DIABLO_`.
- `assets/DIABLO-mark.svg` — Updated SVG palette to `#00E676` / `#00C853` on `#080D0B` / `#101A14`.
- `templates/login.html` — Redesigned login & registration UI with password visibility toggle, remember-me, loading states, and floating animations.
- `templates/dashboard.html` — Redesigned user dashboard with responsive sidebar, real backend stats, squad launcher, live bot controls, history, notices, and account settings.
- `templates/admin.html` — Redesigned admin console with RBAC login gate, user/squad/bulk management, License Manager, engine settings, logs, and security posture view.
- `templates/index.html` — Redesigned live bot console in unified Emerald & Matte Black theme.
- `README.md` — Updated setup, environment, and security instructions.

### Added
- `security_utils.py`
- `license_manager.py`
- `assets/DIABLO-ui.css`
- `assets/DIABLO-fx.js`
- `.env.example`
- `tests/test_system.py`
- `ARCHITECTURE_AND_MODIFIED_FILES.md`, `SECURITY_AUDIT.md`, `LICENSE_SYSTEM_REPORT.md`, `TEST_REPORT.md`

### Removed (Verified Obsolete / Placeholder Files)
- `assets/a`, `templates/a`, `assets/guild-emblem.png` (1-byte empty/corrupt placeholder files)
- `assets/login.html`, `assets/dashboard.html`, `assets/admin.html`, `assets/index.html` (duplicate legacy HTML files; `app.py` serves `templates/*.html`)
