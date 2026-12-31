import os
from urllib.parse import urlsplit
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

def make_redis():
    url = os.getenv("REDIS_URL", "").strip()
    if not url:
        return None
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            return None
        if parsed.scheme == "redis" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            if os.getenv("REDIS_PRIVATE_NETWORK") != "1":
                return None
        return Redis.from_url(url, socket_timeout=3, socket_connect_timeout=3,
                              retry=Retry(NoBackoff(), 0), decode_responses=True)
    except (ValueError, TypeError, RedisError):
        return None
