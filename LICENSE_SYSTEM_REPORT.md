# License System Report — DIABLO GLORY FREE FIRE GLORY SYSTEM

## 1. Architecture & Limitation Disclosure
- **External Licensing Server:** None exists in the original application. Per project requirements, no external licensing server was invented.
- **Implemented Solution:** A local, server-side HMAC-SHA256 signed license system (`license_manager.py`) integrated with `app.py` and the Admin Panel (`/admin-panel` -> License System).

## 2. Features Implemented
- **Signed Key Generation:** `DIABLO-LIC-<base64_payload>.<16_hex_hmac>` via Admin API (`POST /api/admin/license/generate`) or CLI (`python app.py make_license <days> [max_activations] [note]`, fixing the previously broken `make_license_file` call).
- **Server-Side Validation:** Verifies format, HMAC-SHA256 signature, UTC expiration, revocation status, optional installation binding, and maximum activation count.
- **Activation & Duplicate Protection:** `POST /api/admin/license/activate` binds the key to the local `installation_id`, prevents duplicate activation counting on the same server, and blocks activations exceeding `max_activations`.
- **Deactivation & Revocation:** `POST /api/admin/license/deactivate` frees an activation slot or permanently revokes a key.
- **Secret Management:** Signing key is loaded from `DIABLO_LICENSE_SECRET` or auto-generated in `.license_secret` (`0o600`), never hardcoded in source code or returned in API responses.
- **Audit Logging:** All `generate`, `activate`, `deactivate`, `revoke`, `validate_fail`, and `startup_check` events are recorded in `license_audit.json` and viewable in the Admin Panel.
