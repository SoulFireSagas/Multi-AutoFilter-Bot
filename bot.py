# bot.py
import asyncio
import pyromod.listen
import pytz
from datetime import datetime
from pyrogram import Client
from pyrogram.enums import ParseMode

import config
from config import (
    APP_ID, API_HASH, TG_BOT_WORKERS, OWNER_ID,
    DB_URI, DB_NAME, LOGGER, BOT_TOKEN, CHANNEL_ID,
    _DEFAULTS, MEDIA_KEYS, TEXT_KEYS,
)
from database.database import SS_BOTZ
from database.db_premium import PremiumDB
from database.shortlinks import ShortLinkDB


name = """
 BY SS BOTZ
"""


def get_indian_time():
    """Returns the current time in IST."""
    ist = pytz.timezone("Asia/Kolkata")
    return datetime.now(ist)


class Bot(Client):

    def __init__(self):
        super().__init__(
            name="file_store_bot",
            api_hash=API_HASH,
            api_id=APP_ID,
            plugins={"root": "plugins"},
            workers=TG_BOT_WORKERS,
            bot_token=BOT_TOKEN,
        )
        self.LOGGER     = LOGGER
        self.channel_id = CHANNEL_ID

        # DB instances (single bot — collections have no suffix)
        self.db   = SS_BOTZ(DB_URI, DB_NAME)
        self.prem = PremiumDB(DB_URI, DB_NAME)
        self.sl   = ShortLinkDB(DB_NAME)        # shortener tokens

        # in-memory state
        self.pending          = {}
        self.request_log      = {}
        self.chat_data_cache  = {}
        self.photo_cache      = {}   # local path/url -> Telegram file_id
        self.waiters          = {}   # (chat_id, user_id) -> (future, filter)
        self.fallback_log     = {}

    # ═════════════════════════════════════════════════════════════════
    #  DYNAMIC BRANDING
    # ═════════════════════════════════════════════════════════════════

    async def resolve_media(self, key: str) -> tuple[str, str | None]:
        fallback = getattr(config, key.upper(), None) or _DEFAULTS.get(key, "")
        try:
            entry = await self.db.get_media_entry(key, fallback_default=fallback)
            return entry.get("mode", "default"), entry.get("value")
        except Exception:
            return ("default", fallback) if fallback else ("none", None)

    async def resolve_text(self, key: str) -> str:
        fallback = getattr(config, key.upper(), None) or _DEFAULTS.get(key, "")
        try:
            entry = await self.db.get_text_entry(key, fallback_default=fallback)
            val = entry.get("value")
            return val if val is not None else fallback
        except Exception:
            return fallback

    # ═════════════════════════════════════════════════════════════════
    #  BRANDING ACCESSORS (static fallback properties)
    # ═════════════════════════════════════════════════════════════════
    @property
    def start_pic(self):      return config.START_PIC
    @property
    def force_pic(self):      return config.FORCE_PIC
    @property
    def shortener_pic(self):  return config.SHORTENER_PIC
    @property
    def short_msg(self):      return config.SHORT_MSG
    @property
    def non_short_msg(self):  return config.NON_SHORT_MSG
    @property
    def start_msg(self):      return config.START_MSG
    @property
    def force_msg(self):      return config.FORCE_MSG
    @property
    def fallback_msg(self):   return config.FALLBACK_MSG
    @property
    def about_txt(self):      return config.ABOUT_TXT
    @property
    def help_txt(self):       return config.HELP_TXT

    # ═════════════════════════════════════════════════════════════════
    #  LIFECYCLE
    # ═════════════════════════════════════════════════════════════════
    async def start(self):
        self.loop = asyncio.get_running_loop()
        await super().start()
        self.loop = asyncio.get_running_loop()
        usr_bot_me = await self.get_me()
        self.uptime = datetime.now()

        try:
            db_channel = await self.get_chat(self.channel_id)
            self.db_channel = db_channel
            # just verify we can read the channel; don't post a test message
            _ = db_channel.id
        except Exception as e:
            self.LOGGER(__name__).warning(e)
            self.LOGGER(__name__).warning(
                f"Make Sure bot is Admin in DB Channel, "
                f"and Double check the CHANNEL_ID value. "
                f"Current Value: {self.channel_id}"
            )
            self.LOGGER(__name__).info("\nBot Stopped. Join https://t.me/SSbotz_Support")
            try:
                await super().stop()
            except Exception:
                pass
            raise RuntimeError("DB channel check failed") from e

        self.set_parse_mode(ParseMode.HTML)
        self.username = usr_bot_me.username

        await self.db.ensure_indexes()
        await self.sl.ensure_indexes()

        self.LOGGER(__name__).info(
            f"Bot @{self.username} running. DB channel: {self.channel_id}"
        )

        try:
            await self.send_message(
                OWNER_ID,
                text=f"<b><blockquote> Bᴏᴛ @{self.username} Rᴇsᴛᴀʀᴛᴇᴅ</blockquote></b>"
            )
        except Exception:
            pass

    async def stop(self, *args):
        try:
            await super().stop()
            self.LOGGER(__name__).info("Bot stopped.")
        except Exception as e:
            self.LOGGER(__name__).debug(f"stop ignored: {e}")
