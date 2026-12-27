# database/gateway.py
import secrets
from datetime import datetime, timedelta, timezone

from config import DB_NAME, BASE_URL, TURNSTILE_SITE_KEY, TURNSTILE_SECRET_KEY
from database.mongo import get_client

_indexed = False


def _col():
    return get_client()[DB_NAME]["gateway_links"]


def _now():
    return datetime.now(timezone.utc)


def ready() -> bool:
    return bool(BASE_URL and TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY)


async def protect(client, user_id, url, premium_url) -> str:
    """Wrap `url` in a gateway link when Anti-Bypass is on for this bot."""
    cfg = await client.db.get_bypass_cfg()
    if not cfg["gateway"]:
        return url
    return await wrap(client.bot_id, user_id, url, premium_url, cfg["token_ttl"])


async def wrap(bot_id, user_id, url, premium_url, ttl) -> str:
    """Return a gateway link for `url`, or `url` itself if the gateway isn't configured."""
    global _indexed
    if not ready():
        print("[gateway] not configured, sending the short link directly")
        return url
    if not _indexed:
        await _col().create_index("expires_at", expireAfterSeconds=0)
        _indexed = True
    token = secrets.token_urlsafe(24)
    now = _now()
    await _col().insert_one({
        "_id": token, "bot_id": bot_id, "user_id": int(user_id), "url": url,
        "premium_url": premium_url, "created_at": now,
        "expires_at": now + timedelta(seconds=int(ttl)),
        "status": "active", "used_at": None,
    })
    return f"{BASE_URL}/g/{token}"


def _live(token):
    return {"_id": token, "status": "active", "expires_at": {"$gt": _now()}}


async def get_live(token):
    return await _col().find_one(_live(token))


async def consume(token):
    """Atomically mark the link used. Only one request can win."""
    return await _col().find_one_and_update(
        _live(token), {"$set": {"status": "used", "used_at": _now()}})
