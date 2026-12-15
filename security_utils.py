# -*- coding: utf-8 -*-
"""Security utilities for PIYASH VAI — FREE FIRE GLORY SYSTEM."""

import hashlib
import hmac
import os
import re
import secrets
import time
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

PBKDF2_ITERATIONS = 200_000
PBKDF2_PREFIX = "pbkdf2_sha256"

SECURITY_HEADERS: Dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "X-XSS-Protection": "1; mode=block",
}


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        str(password).encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"{PBKDF2_PREFIX}${PBKDF2_ITERATIONS}${salt}${dk}"


def verify_password(password: str, stored_hash: str) -> Tuple[bool, bool]:
    """
    Verify a password against a stored hash.
    Returns (is_valid, needs_rehash).
    Supports PBKDF2-HMAC-SHA256 and legacy unsalted SHA-256 hashes.
    """
    if not password or not stored_hash:
        return False, False
    stored = str(stored_hash).strip()
    if stored.startswith(f"{PBKDF2_PREFIX}$"):
        parts = stored.split("$")
        if len(parts) != 4:
            return False, False
        try:
            iters = int(parts[1])
            salt = bytes.fromhex(parts[2])
            expected_hex = parts[3]
        except Exception:
            return False, False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            str(password).encode("utf-8"),
            salt,
            iters,
        ).hex()
        valid = hmac.compare_digest(dk, expected_hex)
        return valid, (valid and iters < PBKDF2_ITERATIONS)

    # Legacy SHA-256 fallback (64 hex chars)
    if len(stored) == 64 and all(c in "0123456789abcdefABCDEF" for c in stored):
        legacy = hashlib.sha256(str(password).encode("utf-8")).hexdigest()
        valid = hmac.compare_digest(legacy.lower(), stored.lower())
        return valid, valid
    return False, False


class RateLimiter:
    """In-memory sliding-window rate limiter for authentication endpoints."""

    def __init__(self, max_attempts: int = 8, window_seconds: int = 300, lock_seconds: int = 300):
        self.max_attempts = max(1, int(max_attempts))
        self.window_seconds = max(10, int(window_seconds))
        self.lock_seconds = max(10, int(lock_seconds))
        self._failures: Dict[str, List[float]] = {}
        self._locked_until: Dict[str, float] = {}

    def _prune(self, key: str, now: float) -> List[float]:
        cutoff = now - self.window_seconds
        recent = [t for t in self._failures.get(key, []) if t >= cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def is_blocked(self, key: str) -> Tuple[bool, int]:
        now = time.time()
        until = self._locked_until.get(key, 0.0)
        if until > now:
            return True, max(1, int(until - now))
        if key in self._locked_until:
            self._locked_until.pop(key, None)
        return False, 0

    def record_failure(self, key: str) -> Tuple[bool, int]:
        now = time.time()
        recent = self._prune(key, now)
        recent.append(now)
        self._failures[key] = recent
        if len(recent) >= self.max_attempts:
            until = now + self.lock_seconds
            self._locked_until[key] = until
            return True, self.lock_seconds
        return False, 0

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
        self._locked_until.pop(key, None)


_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,32}$")
_DIGITS_RE = re.compile(r"^\d+$")


def validate_username(username: str) -> Tuple[bool, str]:
    u = str(username or "").strip().lower()
    if not _USERNAME_RE.match(u):
        return False, "Username must be 3-32 characters (letters, numbers, underscore only)."
    return True, u


def validate_clan_id(clan_id: str) -> Tuple[bool, str]:
    cid = str(clan_id or "").strip()
    if not _DIGITS_RE.match(cid) or not (5 <= len(cid) <= 20):
        return False, "Guild / Clan ID must be 5-20 digits."
    return True, cid


def validate_uid(uid: str) -> Tuple[bool, str]:
    u = str(uid or "").strip()
    if not _DIGITS_RE.match(u) or not (4 <= len(u) <= 24):
        return False, "UID must be 4-24 digits."
    return True, u


def validate_region(region: str, allowed_regions: Set[str]) -> Tuple[bool, str]:
    reg = str(region or "BD").strip().upper()
    if reg not in allowed_regions:
        return False, f"Unsupported region: {reg}"
    return True, reg


def is_safe_origin(origin_header: Optional[str], request_host: Optional[str], allowed_origins: Optional[Set[str]] = None) -> bool:
    """Validate browser Origin/Referer header on state-changing requests."""
    if not origin_header:
        # Non-browser or same-origin requests without Origin header are allowed
        return True
    try:
        parsed = urlparse(origin_header)
        origin_netloc = (parsed.netloc or "").lower()
    except Exception:
        return False
    if not origin_netloc:
        return False
    if allowed_origins:
        normalized = {o.strip().lower() for o in allowed_origins if o.strip()}
        if origin_header.strip().lower() in normalized or origin_netloc in normalized:
            return True
    if request_host and origin_netloc == request_host.strip().lower():
        return True
    return False


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(24)
