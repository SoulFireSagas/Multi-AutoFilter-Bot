# database/shortlinks.py
import secrets
import string as _string
import time

from datetime import datetime, timezone
from config import SHORT_TOKEN_TTL, DB_NAME
from database.mongo import get_client


def _gen_token(length: int = 12) -> str:
    alphabet = _string.ascii_letters + _string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


class ShortLinkDB:
    """One-time shortener tokens, scoped per bot and per user."""

    def __init__(self, bot_id: str, db_name: str = None):
        client = get_client()
        target_db = db_name or DB_NAME
        db = client[target_db] if target_db else client.get_default_database()
        self.col = db[f"shortlink_tokens_{bot_id}"]
        self._indexed = False

    async def ensure_indexes(self):
        if self._indexed:
            return
        try:
            await self.col.create_index("expires_at", expireAfterSeconds=0)
            self._indexed = True
        except Exception as e:
            print(f"[ShortLinkDB] index warning: {e}")

    async def create(self, user_id: int, code: str, ttl: int = None) -> str:
        await self.ensure_indexes()
        effective_ttl = int(ttl) if ttl is not None else int(SHORT_TOKEN_TTL)
        now = time.time()
        token = _gen_token()
        doc = {
            "_id": token,
            "user_id": int(user_id),
            "code": str(code),
            "created_at": now,
            "expires_at": datetime.fromtimestamp(now + max(1, effective_ttl), timezone.utc),
        }
        await self.col.insert_one(doc)
        return token

    async def consume(self, token: str, user_id: int, min_seconds: int, ttl: int = None):
        """Returns ("ok", code), ("too_fast", None) or ("gone", None)."""
        if not token:
            return "gone", None

        now = time.time()
        owner = {"_id": token, "user_id": int(user_id)}
        live = {**owner, "expires_at": {"$gt": datetime.now(timezone.utc)}}
        ttl = int(ttl if ttl is not None else SHORT_TOKEN_TTL)

        doc = await self.col.find_one(live)
        if not doc or now - doc["created_at"] > ttl:
            await self.col.delete_one(owner)
            return "gone", None

        if now - doc["created_at"] < int(min_seconds):
            return "too_fast", None

        doc = await self.col.find_one_and_delete(live)   # one use only
        return ("ok", doc["code"]) if doc else ("gone", None)
