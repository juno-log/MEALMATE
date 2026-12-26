"""Short-lived cache for shared, non-personal catalog data only."""
import json
import secrets

from redis import RedisError

TTL = 60
MAX_BYTES = 512 * 1024


def invalidate():
    from . import sessions
    if sessions.store is not None:
        try:
            # A reader still fetching the previous generation cannot repopulate it.
            sessions.store.set(sessions.PREFIX + 'catalog:epoch', secrets.token_hex(12))
        except RedisError:
            pass  # All values have a bounded TTL even when Redis is unavailable.


def read(name, load):
    from . import sessions
    db = sessions.store
    if db is None:
        return load()
    prefix = sessions.PREFIX + 'catalog:'
    try:
        epoch, raw = db.mget(prefix+'epoch', prefix+name)
    except RedisError:
        return load()
    if raw:
        try:
            entry = json.loads(raw)
            if entry['epoch'] == epoch:
                return entry['value']
        except (ValueError, KeyError, TypeError):
            pass
    value = load()
    payload = json.dumps(dict(epoch=epoch, value=value), ensure_ascii=False)
    if len(payload.encode()) <= MAX_BYTES:
        try:
            db.setex(prefix+name, TTL, payload)
        except RedisError:
            pass
    return value
