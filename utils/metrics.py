"""Tiny in-memory counters for /stats (reset when the bot restarts)."""
import time
from collections import deque

_started = time.time()
_counts: dict[str, int] = {}
_lat: deque = deque(maxlen=300)


def hit(name: str, n: int = 1):
    _counts[name] = _counts.get(name, 0) + n


def latency(seconds: float):
    _lat.append(seconds)


def snapshot() -> dict:
    lat = sorted(_lat)
    return {
        "uptime_h": (time.time() - _started) / 3600,
        "counts": dict(_counts),
        "avg": (sum(lat) / len(lat)) if lat else 0.0,
        "p90": lat[int(len(lat) * 0.9) - 1] if len(lat) >= 5 else (lat[-1] if lat else 0.0),
        "samples": len(lat),
    }
