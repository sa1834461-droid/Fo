# -*- coding: utf-8 -*-
"""
maruf_engine.py — Bridge between JXE Web System (app.py) and MARUF-FAST (bot.py)
Provides the exact interface expected by app.py while running MARUF-FAST's TCP/UDP bot engine.
"""

import asyncio
import time
from typing import Any, Dict, Optional

import bot as maruf_bot

MAX_CONCURRENT_MATCHES = 20
MATCH_IDLE_TIMEOUT = 60.0
MATCH_SEARCH_TIMEOUT = 30.0
TOKEN_CACHE_TTL = 14400

_bot_state = None
_token_cache: Dict[str, dict] = {}
_team_states: Dict[str, dict] = {}
_team_lock = asyncio.Lock()

_update_cache = None
_update_cache_time = 0.0
_update_lock = asyncio.Lock()
_UPDATE_TTL = 1800.0


def set_bot_state(bs):
    global _bot_state
    _bot_state = bs
    maruf_bot.set_bot_state(bs)


def cache_get(uid: str) -> Optional[dict]:
    entry = _token_cache.get(str(uid))
    if not entry:
        return None
    if time.time() - float(entry.get("_cached_at", 0)) > TOKEN_CACHE_TTL:
        _token_cache.pop(str(uid), None)
        return None
    return entry


def cache_set(uid: str, entry: dict):
    if isinstance(entry, dict):
        copy = dict(entry)
        copy["_cached_at"] = time.time()
        _token_cache[str(uid)] = copy


def cache_invalidate(uid: str):
    _token_cache.pop(str(uid), None)


def cancel_matches_for_uid(uid: str):
    s = str(uid)
    targets = {s}
    if _bot_state is not None:
        resolved = _bot_state._resolve_uid(s)
        if resolved:
            targets.add(str(resolved))
        alt = _bot_state.game_to_auth_id.get(resolved) or _bot_state.auth_to_game_id.get(s)
        if alt:
            targets.add(str(alt))

    for t_id in targets:
        tasks = maruf_bot.active_match_tasks.get(t_id)
        if tasks:
            for t in list(tasks):
                try:
                    t.cancel()
                except Exception:
                    pass
        if _bot_state is not None:
            _bot_state.close_writers_for_account(t_id)


async def _get_update_info():
    global _update_cache, _update_cache_time
    async with _update_lock:
        if _update_cache and (time.time() - _update_cache_time) < _UPDATE_TTL:
            return _update_cache
        res = await maruf_bot.update()
        if res and res[0] and res[2] and res[3]:
            _update_cache = res
            _update_cache_time = time.time()
        return res


async def _get_or_create_team_shared(group_id: str, guest_uid: Any, clan_override: Optional[str] = None) -> dict:
    gid = str(group_id or "default")
    async with _team_lock:
        shared = _team_states.get(gid)
        if not shared:
            shared = {
                "group_id": gid,
                "clan_id": clan_override or maruf_bot.target_clan_id,
                "all_account_ids": [guest_uid],
                "leader_uid": guest_uid,
                "online_events": {},
                "all_joined": asyncio.Event(),
                "account_id_map": {},
                "cycle_done": {},
                "paused": False,
            }
            _team_states[gid] = shared
        else:
            if guest_uid not in shared["all_account_ids"]:
                shared["all_account_ids"].append(guest_uid)
            if clan_override:
                shared["clan_id"] = clan_override
        return shared


async def refresh_account_profile(account_data_or_uid: Any):
    if _bot_state is None:
        return None
    uid = str(account_data_or_uid.get("uid") if isinstance(account_data_or_uid, dict) else account_data_or_uid)
    acc = _bot_state.get_account(uid)
    if acc:
        _bot_state.log(f"[REFRESH] Profile synced for {acc.get('nickname', uid)} (UID: {uid})", "info")
    return acc


async def account_loop_guest(
    uid: str,
    password: str,
    region_override: Optional[str] = None,
    clan_override: Optional[str] = None,
    group_id: str = "default",
):
    uid_str = str(uid)
    try:
        guest_uid_int = int(uid_str)
    except ValueError:
        guest_uid_int = uid_str

    shared = await _get_or_create_team_shared(group_id, guest_uid_int, clan_override=clan_override)

    def _on_login_data(info: dict):
        entry = {
            "uid": uid_str,
            "password": str(password),
            "account_id": info.get("account_id", uid_str),
            "nickname": info.get("nickname", ""),
            "region": info.get("region", region_override or "BD"),
            "token": info.get("token", ""),
            "server_url": info.get("server_url", ""),
            "level": info.get("level", 2),
            "exp": info.get("exp", 0),
        }
        cache_set(uid_str, entry)

    shared["on_login_data"] = _on_login_data

    while True:
        try:
            if _bot_state is not None and _bot_state.is_paused(uid_str):
                _bot_state.update_status(uid_str, "PAUSED", 0)
                await asyncio.sleep(2.0)
                continue

            upd = await _get_update_info()
            if not upd or not upd[0] or not upd[2] or not upd[3]:
                if _bot_state is not None:
                    _bot_state.log(f"[MARUF] version update() failed for {uid_str}, retrying in 5s...", "warning")
                await asyncio.sleep(1.5)
                continue

            game_version, release_version, login_url, gop_url_1, gop_url_2, vercfg_sign, field_106 = upd

            await maruf_bot.run_account(
                guest_uid_int,
                str(password),
                game_version,
                release_version,
                login_url,
                gop_url_1,
                vercfg_sign,
                field_106,
                shared,
            )

        except asyncio.CancelledError:
            cancel_matches_for_uid(uid_str)
            raise
        except Exception as e:
            if _bot_state is not None:
                _bot_state.log(f"[MARUF] Account {uid_str} error: {e} — reconnecting in 5s", "error")
                _bot_state.update_status(uid_str, "CONNECTING", 0)

        await asyncio.sleep(1.5)
