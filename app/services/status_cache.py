"""Short-lived cache for dashboard ONLINE/OFFLINE probes."""

import threading
import time

_lock = threading.Lock()
_cache = {}

# ONLINE can stay cached longer; OFFLINE should recheck quickly (false negatives).
ONLINE_TTL_SECONDS = 45
OFFLINE_TTL_SECONDS = 15


def get(name):
    with _lock:
        item = _cache.get(name)
        if not item:
            return None
        if item["expires_at"] < time.monotonic():
            _cache.pop(name, None)
            return None
        return dict(item["value"])


def set(name, value, ttl=None):
    if ttl is None:
        ttl = (
            ONLINE_TTL_SECONDS
            if (value or {}).get("status") == "ONLINE"
            else OFFLINE_TTL_SECONDS
        )
    with _lock:
        _cache[name] = {
            "expires_at": time.monotonic() + max(int(ttl), 1),
            "value": dict(value),
        }


def clear():
    with _lock:
        _cache.clear()

