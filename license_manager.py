# -*- coding: utf-8 -*-
"""
Local Server-Side License System for PIYASH VAI — FREE FIRE GLORY SYSTEM.

Note: This application has no external licensing server. All license generation,
HMAC-SHA256 signing, validation, activation/deactivation, and audit logging are
performed locally on the server.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import socket
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class LicenseManager:
    def __init__(self, base_dir: str, secret: Optional[bytes] = None, fallback_expiry: Optional[str] = None):
        self.base_dir = os.path.abspath(base_dir)
        self.licenses_file = os.path.join(self.base_dir, "licenses.json")
        self.audit_file = os.path.join(self.base_dir, "license_audit.json")
        self.secret_file = os.path.join(self.base_dir, ".license_secret")
        self.fallback_expiry = (fallback_expiry or "").strip() or None
        self._secret = secret if secret is not None else self._load_or_create_secret()

    def _load_or_create_secret(self) -> bytes:
        env_secret = os.environ.get("PIYASH_LICENSE_SECRET", "").strip()
        if env_secret:
            return env_secret.encode("utf-8")
        if os.path.exists(self.secret_file):
            try:
                with open(self.secret_file, "r", encoding="utf-8") as f:
                    raw = f.read().strip()
                if raw:
                    return bytes.fromhex(raw)
            except Exception:
                pass
        generated = os.urandom(32)
        try:
            with open(self.secret_file, "w", encoding="utf-8") as f:
                f.write(generated.hex())
            try:
                os.chmod(self.secret_file, 0o600)
            except Exception:
                pass
        except Exception:
            pass
        return generated

    def get_installation_id(self) -> str:
        raw = f"{socket.gethostname()}::{self.base_dir}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16].upper()

    def _load_store(self) -> Dict[str, Any]:
        if os.path.exists(self.licenses_file):
            try:
                with open(self.licenses_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    data.setdefault("licenses", {})
                    data.setdefault("active_key_id", None)
                    return data
            except Exception:
                pass
        return {"licenses": {}, "active_key_id": None}

    def _save_store(self, store: Dict[str, Any]) -> None:
        with open(self.licenses_file, "w", encoding="utf-8") as f:
            json.dump(store, f, indent=2)

    def _load_audit(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.audit_file):
            try:
                with open(self.audit_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return []

    def _append_audit(self, event: str, detail: str, key_id: Optional[str] = None, ok: bool = True) -> None:
        logs = self._load_audit()
        logs.append({
            "ts": int(time.time()),
            "iso": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "event": event,
            "key_id": key_id or "-",
            "ok": bool(ok),
            "detail": str(detail),
        })
        if len(logs) > 500:
            logs = logs[-500:]
        try:
            with open(self.audit_file, "w", encoding="utf-8") as f:
                json.dump(logs, f, indent=2)
        except Exception:
            pass

    def _sign_payload(self, payload_b64: str) -> str:
        return hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).hexdigest()[:16].upper()

    @staticmethod
    def _key_hash(key: str) -> str:
        return hashlib.sha256(str(key).strip().encode("utf-8")).hexdigest()

    def generate_license_key(
        self,
        days: int = 30,
        max_activations: int = 1,
        note: str = "",
        bound_host: str = "any",
    ) -> Dict[str, Any]:
        days = max(1, min(3650, int(days)))
        max_activations = max(1, min(100, int(max_activations)))
        now = int(time.time())
        expires_at = now + days * 86400
        key_id = secrets.token_hex(4).upper()
        payload = {
            "id": key_id,
            "iat": now,
            "exp": expires_at,
            "max": max_activations,
            "host": str(bound_host or "any").strip() or "any",
            "note": str(note or "").strip()[:120],
        }
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        payload_b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        sig = self._sign_payload(payload_b64)
        key = f"PIYASH-LIC-{payload_b64}.{sig}"

        store = self._load_store()
        store["licenses"][key_id] = {
            "key_id": key_id,
            "key_hash": self._key_hash(key),
            "issued_at": now,
            "expires_at": expires_at,
            "max_activations": max_activations,
            "bound_host": payload["host"],
            "note": payload["note"],
            "activations": [],
            "revoked": False,
        }
        self._save_store(store)
        self._append_audit("generate", f"Issued {days}d license (max_activations={max_activations})", key_id=key_id, ok=True)
        return {
            "ok": True,
            "key": key,
            "key_id": key_id,
            "days": days,
            "expires_at": expires_at,
            "expires_iso": datetime.fromtimestamp(expires_at, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "max_activations": max_activations,
            "bound_host": payload["host"],
            "note": payload["note"],
        }

    def validate_license_key(self, key: str, installation_id: Optional[str] = None) -> Dict[str, Any]:
        raw_key = str(key or "").strip()
        if not raw_key.startswith("PIYASH-LIC-") or "." not in raw_key:
            return {"ok": False, "error": "Invalid license key format."}
        body = raw_key[len("PIYASH-LIC-"):]
        try:
            payload_b64, sig = body.rsplit(".", 1)
        except ValueError:
            return {"ok": False, "error": "Malformed license key."}

        expected_sig = self._sign_payload(payload_b64)
        if not hmac.compare_digest(sig.upper(), expected_sig):
            self._append_audit("validate_fail", "Signature verification failed", ok=False)
            return {"ok": False, "error": "License signature verification failed."}

        try:
            padded = payload_b64 + "=" * (-len(payload_b64) % 4)
            payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        except Exception:
            return {"ok": False, "error": "Corrupted license payload."}

        key_id = str(payload.get("id") or "")
        exp = int(payload.get("exp") or 0)
        now = int(time.time())
        if now >= exp:
            self._append_audit("validate_fail", "License expired", key_id=key_id, ok=False)
            return {"ok": False, "error": "License has expired.", "key_id": key_id, "expires_at": exp}

        bound_host = str(payload.get("host") or "any")
        inst_id = installation_id or self.get_installation_id()
        if bound_host not in ("any", "*", "") and bound_host.upper() != inst_id.upper():
            return {"ok": False, "error": f"License is bound to installation {bound_host}.", "key_id": key_id}

        store = self._load_store()
        rec = store["licenses"].get(key_id)
        if rec:
            if rec.get("revoked"):
                return {"ok": False, "error": "License has been revoked.", "key_id": key_id}
            if rec.get("key_hash") and not hmac.compare_digest(rec["key_hash"], self._key_hash(raw_key)):
                return {"ok": False, "error": "License key mismatch.", "key_id": key_id}

        return {
            "ok": True,
            "key_id": key_id,
            "issued_at": int(payload.get("iat") or 0),
            "expires_at": exp,
            "max_activations": int(payload.get("max") or 1),
            "bound_host": bound_host,
            "note": str(payload.get("note") or ""),
            "remaining_seconds": max(0, exp - now),
        }

    def activate_license(self, key: str, installation_id: Optional[str] = None) -> Dict[str, Any]:
        inst_id = (installation_id or self.get_installation_id()).upper()
        val = self.validate_license_key(key, installation_id=inst_id)
        if not val.get("ok"):
            return val

        key_id = val["key_id"]
        store = self._load_store()
        rec = store["licenses"].get(key_id)
        if rec is None:
            rec = {
                "key_id": key_id,
                "key_hash": self._key_hash(key),
                "issued_at": val["issued_at"],
                "expires_at": val["expires_at"],
                "max_activations": val["max_activations"],
                "bound_host": val["bound_host"],
                "note": val["note"],
                "activations": [],
                "revoked": False,
            }
            store["licenses"][key_id] = rec

        activations = rec.setdefault("activations", [])
        already_active = any(a.get("installation_id") == inst_id for a in activations)
        if already_active:
            store["active_key_id"] = key_id
            self._save_store(store)
            self._append_audit("activate", f"Re-verified activation on {inst_id}", key_id=key_id, ok=True)
            return {**val, "already_activated": True, "installation_id": inst_id}

        if len(activations) >= int(rec.get("max_activations", 1)):
            self._append_audit("activate_denied", f"Max activations reached ({len(activations)})", key_id=key_id, ok=False)
            return {"ok": False, "error": "Maximum activations reached for this license key.", "key_id": key_id}

        activations.append({
            "installation_id": inst_id,
            "activated_at": int(time.time()),
            "host": socket.gethostname(),
        })
        store["active_key_id"] = key_id
        self._save_store(store)
        self._append_audit("activate", f"Activated on installation {inst_id}", key_id=key_id, ok=True)
        return {**val, "already_activated": False, "installation_id": inst_id}

    def deactivate_license(self, key_or_id: str, installation_id: Optional[str] = None, revoke: bool = False) -> Dict[str, Any]:
        raw = str(key_or_id or "").strip()
        key_id = raw
        if raw.startswith("PIYASH-LIC-"):
            val = self.validate_license_key(raw)
            if val.get("key_id"):
                key_id = val["key_id"]
        key_id = key_id.upper()
        store = self._load_store()
        rec = store["licenses"].get(key_id)
        if not rec:
            return {"ok": False, "error": "License record not found."}

        inst_id = (installation_id or self.get_installation_id()).upper()
        if revoke:
            rec["revoked"] = True
            rec["activations"] = []
            if store.get("active_key_id") == key_id:
                store["active_key_id"] = None
            self._save_store(store)
            self._append_audit("revoke", "License revoked by admin", key_id=key_id, ok=True)
            return {"ok": True, "key_id": key_id, "revoked": True}

        before = len(rec.get("activations", []))
        rec["activations"] = [a for a in rec.get("activations", []) if a.get("installation_id") != inst_id]
        if store.get("active_key_id") == key_id:
            store["active_key_id"] = None
        self._save_store(store)
        self._append_audit("deactivate", f"Deactivated installation {inst_id} (removed={before - len(rec['activations'])})", key_id=key_id, ok=True)
        return {"ok": True, "key_id": key_id, "deactivated": True}

    def get_license_status(self) -> Dict[str, Any]:
        now = int(time.time())
        inst_id = self.get_installation_id()
        store = self._load_store()
        active_id = store.get("active_key_id")
        rec = store["licenses"].get(active_id) if active_id else None

        if rec and not rec.get("revoked"):
            exp = int(rec.get("expires_at") or 0)
            rem = max(0, exp - now)
            status = "ACTIVE" if rem > 86400 * 7 else ("EXPIRING_SOON" if rem > 0 else "EXPIRED")
            return {
                "ok": rem > 0,
                "mode": "LOCAL_SIGNED_KEY",
                "status": status,
                "key_id": rec.get("key_id"),
                "installation_id": inst_id,
                "expires_at": exp,
                "expires_iso": datetime.fromtimestamp(exp, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                "remaining_seconds": rem,
                "days_left": rem // 86400,
                "hours_left": (rem % 86400) // 3600,
                "activations_used": len(rec.get("activations", [])),
                "max_activations": int(rec.get("max_activations", 1)),
                "external_server": False,
                "note": rec.get("note", ""),
            }

        # Fallback to configured expiry window if present
        if self.fallback_expiry:
            try:
                s = self.fallback_expiry.replace("Z", "+00:00")
                dt = datetime.fromisoformat(s) if "T" in s else datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                exp = int(dt.timestamp())
                rem = max(0, exp - now)
                status = "ACTIVE" if rem > 86400 * 7 else ("EXPIRING_SOON" if rem > 0 else "EXPIRED")
                return {
                    "ok": rem > 0,
                    "mode": "CONFIGURED_EXPIRY",
                    "status": status,
                    "key_id": "SYSTEM-ENV",
                    "installation_id": inst_id,
                    "expires_at": exp,
                    "expires_iso": dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
                    "remaining_seconds": rem,
                    "days_left": rem // 86400,
                    "hours_left": (rem % 86400) // 3600,
                    "activations_used": 1,
                    "max_activations": 1,
                    "external_server": False,
                    "note": "Local server-side expiry configuration",
                }
            except Exception:
                pass

        return {
            "ok": False,
            "mode": "UNLICENSED",
            "status": "UNLICENSED",
            "key_id": None,
            "installation_id": inst_id,
            "expires_at": 0,
            "expires_iso": None,
            "remaining_seconds": 0,
            "days_left": 0,
            "hours_left": 0,
            "activations_used": 0,
            "max_activations": 0,
            "external_server": False,
            "note": "No active license key. Generate and activate one in Admin Panel or CLI.",
        }

    def list_licenses(self) -> List[Dict[str, Any]]:
        store = self._load_store()
        active_id = store.get("active_key_id")
        now = int(time.time())
        out = []
        for k, v in store.get("licenses", {}).items():
            exp = int(v.get("expires_at") or 0)
            out.append({
                "key_id": k,
                "issued_at": v.get("issued_at", 0),
                "expires_at": exp,
                "expires_iso": datetime.fromtimestamp(exp, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC") if exp else "",
                "max_activations": v.get("max_activations", 1),
                "activations": v.get("activations", []),
                "bound_host": v.get("bound_host", "any"),
                "note": v.get("note", ""),
                "revoked": bool(v.get("revoked", False)),
                "is_active_on_server": (k == active_id and not v.get("revoked") and exp > now),
                "is_expired": (now >= exp),
            })
        out.sort(key=lambda x: x.get("issued_at", 0), reverse=True)
        return out

    def get_audit_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        logs = self._load_audit()
        return list(reversed(logs[-max(1, min(200, int(limit))):]))
