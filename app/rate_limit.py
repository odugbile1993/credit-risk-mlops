"""
Per-client rate limiting.

A simple in-memory sliding window: each client may make
CREDIT_API_RATE_LIMIT requests per minute (default 60).

This protects a single server process. A deployment with
several processes or servers needs a shared store such as
Redis in place of the in-memory dictionary.
"""

import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException

WINDOW_SECONDS = 60
DEFAULT_LIMIT = 60


def get_limit() -> int:
    """Requests allowed per client per minute."""

    try:
        return max(1, int(os.getenv("CREDIT_API_RATE_LIMIT", DEFAULT_LIMIT)))
    except ValueError:
        return DEFAULT_LIMIT


class RateLimiter:
    """Sliding-window request counter keyed by client name."""

    def __init__(self):
        self._calls = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, client: str, cost: int = 1) -> int:
        """
        Record a request and enforce the limit.

        Parameters
        ----------
        client : str
        cost : int
            How many requests this call counts as. A batch of
            ten borrowers costs ten.

        Returns
        -------
        int
            Requests remaining in the current window.

        Raises
        ------
        HTTPException
            429 when the client is over its limit.
        """

        limit = get_limit()
        now = time.monotonic()

        with self._lock:
            calls = self._calls[client]

            while calls and now - calls[0] >= WINDOW_SECONDS:
                calls.popleft()

            if len(calls) + cost > limit:
                retry_after = (
                    int(WINDOW_SECONDS - (now - calls[0])) + 1
                    if calls
                    else WINDOW_SECONDS
                )
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"Rate limit exceeded: {limit} requests "
                        f"per minute"
                    ),
                    headers={"Retry-After": str(retry_after)},
                )

            calls.extend([now] * cost)

            return limit - len(calls)

    def reset(self):
        """Clear all counters (used in tests)."""

        with self._lock:
            self._calls.clear()


limiter = RateLimiter()
