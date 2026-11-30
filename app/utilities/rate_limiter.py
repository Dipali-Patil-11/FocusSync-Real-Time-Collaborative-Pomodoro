import time
import threading
from collections import deque
from functools import wraps
from flask import request, jsonify, current_app


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter for public endpoints."""

    def __init__(self):
        self._lock = threading.Lock()
        self._hits = {}

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now))
                return False, retry_after
            bucket.append(now)
            return True, 0


rate_limiter = SlidingWindowRateLimiter()


def limit_requests(max_requests: int, window_seconds: int, scope: str):
    """Decorator to rate-limit endpoints by client IP and scope in production."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if current_app.config.get('TESTING') and not current_app.config.get('ENFORCE_RATE_LIMIT_IN_TESTS'):
                return fn(*args, **kwargs)

            client_ip = request.remote_addr or 'unknown'
            key = f"{scope}:{client_ip}"
            allowed, retry_after = rate_limiter.is_allowed(key, max_requests, window_seconds)
            if not allowed:
                resp = jsonify({
                    "success": False,
                    "message": f"Too many requests. Please try again in {retry_after} seconds."
                })
                resp.status_code = 429
                resp.headers['Retry-After'] = str(retry_after)
                return resp
            return fn(*args, **kwargs)
        return wrapper
    return decorator
