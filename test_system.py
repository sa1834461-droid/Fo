# -*- coding: utf-8 -*-
"""Automated test suite for PIYASH VAI — FREE FIRE GLORY SYSTEM."""

import ast
import asyncio
import glob
import hashlib
import json
import os
import re
import sys
import tempfile
import types
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from license_manager import LicenseManager
from security_utils import (
    RateLimiter,
    hash_password,
    is_safe_origin,
    validate_clan_id,
    validate_region,
    validate_uid,
    validate_username,
    verify_password,
)


class TestSecurityUtils(unittest.TestCase):
    def test_pbkdf2_hash_and_verify(self):
        h = hash_password("MyStrongPass123!")
        self.assertTrue(h.startswith("pbkdf2_sha256$"))
        ok, rehash = verify_password("MyStrongPass123!", h)
        self.assertTrue(ok)
        self.assertFalse(rehash)
        bad, _ = verify_password("WrongPass", h)
        self.assertFalse(bad)

    def test_legacy_sha256_upgrade_flag(self):
        legacy = hashlib.sha256(b"legacy123").hexdigest()
        ok, rehash = verify_password("legacy123", legacy)
        self.assertTrue(ok)
        self.assertTrue(rehash)

    def test_rate_limiter(self):
        rl = RateLimiter(max_attempts=3, window_seconds=60, lock_seconds=60)
        for _ in range(2):
            blocked, _ = rl.record_failure("ip:1.2.3.4")
            self.assertFalse(blocked)
        blocked, retry = rl.record_failure("ip:1.2.3.4")
        self.assertTrue(blocked)
        self.assertGreater(retry, 0)
        is_blk, _ = rl.is_blocked("ip:1.2.3.4")
        self.assertTrue(is_blk)
        rl.reset("ip:1.2.3.4")
        self.assertFalse(rl.is_blocked("ip:1.2.3.4")[0])

    def test_input_validators(self):
        self.assertTrue(validate_username("piyash_01")[0])
        self.assertFalse(validate_username("ab")[0])
        self.assertFalse(validate_username("bad!user")[0])
        self.assertTrue(validate_clan_id("3101807266")[0])
        self.assertFalse(validate_clan_id("abc123")[0])
        self.assertTrue(validate_uid("12345678")[0])
        self.assertFalse(validate_uid("12")[0])
        self.assertTrue(validate_region("bd", {"BD", "IND"})[0])
        self.assertFalse(validate_region("XX", {"BD", "IND"})[0])

    def test_origin_check(self):
        self.assertTrue(is_safe_origin(None, "localhost:20002"))
        self.assertTrue(is_safe_origin("http://localhost:20002/login", "localhost:20002"))
        self.assertFalse(is_safe_origin("https://evil.example.com", "localhost:20002"))
        self.assertTrue(is_safe_origin("https://panel.piyash.example", "localhost:20002", {"panel.piyash.example"}))


class TestLicenseManager(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lm = LicenseManager(self.tmp.name, secret=b"test-secret-key-0123456789")

    def tearDown(self):
        self.tmp.cleanup()

    def test_generate_validate_activate_deactivate(self):
        gen = self.lm.generate_license_key(days=30, max_activations=1, note="Unit test")
        self.assertTrue(gen["ok"])
        key = gen["key"]
        self.assertTrue(key.startswith("PIYASH-LIC-"))

        val = self.lm.validate_license_key(key)
        self.assertTrue(val["ok"])

        # Tamper detection
        tampered = key[:-4] + "0000"
        self.assertFalse(self.lm.validate_license_key(tampered)["ok"])

        # Activation & duplicate activation on same installation
        act1 = self.lm.activate_license(key, installation_id="HOST-A")
        self.assertTrue(act1["ok"])
        self.assertFalse(act1["already_activated"])

        act1_dup = self.lm.activate_license(key, installation_id="HOST-A")
        self.assertTrue(act1_dup["ok"])
        self.assertTrue(act1_dup["already_activated"])

        # Max activation enforcement on different installation
        act2 = self.lm.activate_license(key, installation_id="HOST-B")
        self.assertFalse(act2["ok"])

        # Status check
        st = self.lm.get_license_status()
        self.assertTrue(st["ok"])
        self.assertEqual(st["mode"], "LOCAL_SIGNED_KEY")
        self.assertFalse(st["external_server"])

        # Deactivation & Revocation
        deact = self.lm.deactivate_license(gen["key_id"], installation_id="HOST-A", revoke=False)
        self.assertTrue(deact["ok"])
        act2_after = self.lm.activate_license(key, installation_id="HOST-B")
        self.assertTrue(act2_after["ok"])

        rev = self.lm.deactivate_license(gen["key_id"], revoke=True)
        self.assertTrue(rev["ok"])
        self.assertFalse(self.lm.validate_license_key(key)["ok"])
        self.assertGreater(len(self.lm.get_audit_logs()), 0)


class TestBrandingAndRoutes(unittest.TestCase):
    def test_templates_branding_and_api_contracts(self):
        with open(os.path.join(PROJECT_ROOT, "app.py"), "r", encoding="utf-8") as f:
            app_src = f.read()
        ast.parse(app_src)
        defined_routes = set(re.findall(r'add_(?:get|post|put|delete)\("(/api/[^"]+)"', app_src))

        for path in sorted(glob.glob(os.path.join(PROJECT_ROOT, "templates", "*.html"))):
            with open(path, "r", encoding="utf-8") as f:
                html = f.read()
            low = html.lower()
            self.assertNotIn("bwb-theme", low, f"Legacy bwb-theme in {path}")
            self.assertNotIn("tom_txp", low, f"Legacy TOM_TxP in {path}")
            self.assertNotIn("piyashvai", low, f"Exposed default password string in {path}")
            self.assertIn("piyash vai", low, f"Missing PIYASH VAI branding in {path}")
            self.assertIn("/assets/piyash-ui.css", html)
            self.assertIn("/assets/piyash-fx.js", html)

            called_apis = set(re.findall(r'(/api/[a-zA-Z0-9_/-]+)', html))
            for api_path in called_apis:
                self.assertIn(api_path, defined_routes, f"{api_path} called in {path} not found in app.py")

    def test_guest_generator_prefix(self):
        with open(os.path.join(PROJECT_ROOT, "guest_generator.py"), "r", encoding="utf-8") as f:
            gg = f.read()
        self.assertNotIn("TOM_TxP_", gg)
        self.assertIn("PIYASH_", gg)


class TestMockedBackendRBAC(unittest.TestCase):
    """Test app.py route handlers and RBAC using lightweight mocked aiohttp/Crypto."""

    def test_rbac_enforcement(self):
        # Install minimal mocks only for packages absent in sandbox
        def _json_resp(data, status=200, headers=None):
            return types.SimpleNamespace(
                status=status,
                text=json.dumps(data),
                data=data,
                headers=dict(headers or {}),
                cookies={},
                set_cookie=lambda *a, **kw: None,
                del_cookie=lambda *a, **kw: None,
            )

        aiohttp_mod = types.ModuleType("aiohttp")
        web_mod = types.ModuleType("aiohttp.web")
        web_mod.Response = lambda text="", status=200, content_type="text/plain", headers=None, charset=None: types.SimpleNamespace(status=status, text=text, headers=dict(headers or {}))
        web_mod.json_response = _json_resp
        web_mod.middleware = lambda fn: fn
        web_mod.Application = lambda **kw: types.SimpleNamespace(router=types.SimpleNamespace(add_get=lambda *a, **k: None, add_post=lambda *a, **k: None, add_static=lambda *a, **k: None))
        aiohttp_mod.web = web_mod

        crypto_mod = types.ModuleType("Crypto")
        cipher_mod = types.ModuleType("Crypto.Cipher")
        cipher_mod.AES = types.SimpleNamespace(MODE_CBC=2, new=lambda *a, **k: None)
        util_mod = types.ModuleType("Crypto.Util")
        pad_mod = types.ModuleType("Crypto.Util.Padding")
        pad_mod.pad = lambda x, n: x
        pad_mod.unpad = lambda x, n: x

        httpx_mod = types.ModuleType("httpx")
        httpx_mod.AsyncClient = lambda **k: None
        pb_dec_mod = types.ModuleType("protobuf_decoder")
        pb_dec_sub = types.ModuleType("protobuf_decoder.protobuf_decoder")
        pb_dec_sub.Parser = lambda: None

        br_mod = types.ModuleType("br_engine")
        br_mod.set_bot_state = lambda s: None
        br_mod.MAX_CONCURRENT_MATCHES = 2
        br_mod.MATCH_IDLE_TIMEOUT = 30.0
        br_mod.MATCH_SEARCH_TIMEOUT = 60.0
        br_mod.TOKEN_CACHE_TTL = 21600

        saved = {}
        mocks = {
            "aiohttp": aiohttp_mod,
            "aiohttp.web": web_mod,
            "Crypto": crypto_mod,
            "Crypto.Cipher": cipher_mod,
            "Crypto.Util": util_mod,
            "Crypto.Util.Padding": pad_mod,
            "httpx": httpx_mod,
            "protobuf_decoder": pb_dec_mod,
            "protobuf_decoder.protobuf_decoder": pb_dec_sub,
            "br_engine": br_mod,
            "bbpb": types.ModuleType("bbpb"),
        }
        for k, v in mocks.items():
            saved[k] = sys.modules.get(k)
            sys.modules[k] = v

        try:
            import importlib
            if "app" in sys.modules:
                del sys.modules["app"]
            app_mod = importlib.import_module("app")

            anon_req = types.SimpleNamespace(cookies={}, headers={}, remote="127.0.0.1", host="localhost:20002", method="GET", path="/api/stats")
            r1 = asyncio.run(app_mod.api_stats(anon_req))
            self.assertEqual(r1.status, 401)
            r2 = asyncio.run(app_mod.api_admin_stats(anon_req))
            self.assertEqual(r2.status, 403)
            r3 = asyncio.run(app_mod.api_admin_license(anon_req))
            self.assertEqual(r3.status, 403)

            # Standard user cannot access admin endpoints
            app_mod._sessions["user_tok"] = {"username": "normaluser", "is_admin": False, "expires_at": 9999999999}
            user_req = types.SimpleNamespace(cookies={"session": "user_tok"}, headers={}, remote="127.0.0.1", host="localhost:20002", method="GET", path="/api/admin/stats")
            r4 = asyncio.run(app_mod.api_admin_stats(user_req))
            self.assertEqual(r4.status, 403)
            r5 = asyncio.run(app_mod.api_stats(user_req))
            self.assertEqual(r5.status, 200)

            # Admin can access admin license & security endpoints
            app_mod._sessions["adm_tok"] = {"username": "__admin__", "is_admin": True, "expires_at": 9999999999}
            adm_req = types.SimpleNamespace(cookies={"session": "adm_tok"}, headers={}, remote="127.0.0.1", host="localhost:20002", method="GET", path="/api/admin/security")
            r6 = asyncio.run(app_mod.api_admin_security(adm_req))
            self.assertEqual(r6.status, 200)
            self.assertTrue(r6.data["ok"])
            self.assertTrue(r6.data["csrf_origin_check"])
        finally:
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v


if __name__ == "__main__":
    unittest.main(verbosity=2)
