"""Per-IP request throttling for public endpoints.

Be clear about what this is: an in-process, in-memory speed bump. The store is
per worker, Render can run more than one, and every deploy resets it. It stops
a script writing ten thousand rows in an afternoon. It is not a control, and
the real remedies for junk data are the `source` filter and the admin's delete.

The limit is per endpoint on purpose. `/auth/check-email` wants 5 per minute
because a human checks one address. A public marketing form wants far more:
everyone on one venue's wifi shares a single NAT'd address, so a tight limit
there locks out the sixth person in a queue rather than an attacker.
"""
import time
from collections import defaultdict
from typing import Callable

from fastapi import HTTPException, Request

TOO_MANY = "Too many attempts. Please wait before trying again."


def rate_limiter(limit: int, window_seconds: int) -> Callable[[Request], None]:
    """Build a FastAPI dependency allowing `limit` requests per IP per window.

    Each call gets its own store, so limits never bleed between endpoints.
    """
    seen: dict[str, list[float]] = defaultdict(list)

    def check(request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        recent = [t for t in seen[ip] if now - t < window_seconds]
        if len(recent) >= limit:
            seen[ip] = recent
            raise HTTPException(status_code=429, detail=TOO_MANY)
        recent.append(now)
        seen[ip] = recent

    return check
