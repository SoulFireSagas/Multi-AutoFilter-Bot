# config.py
import os
import logging


def _int(name: str, default: int = 0) -> int:
    try:
        return int(os.environ.get(name, "").strip())
    except ValueError:
        return default


# ═══════════════════════════════════════════════════════════════════════
#  BOT DEFAULTS  (override any of them with <NAME> env variables)
# ═══════════════════════════════════════════════════════════════════════
_DEFAULTS = {
    "start_pic":     "img/start.png",
    "force_pic":     "img/fsub.png",
    "shortener_pic": "img/shortner.jpg",

    "short_msg": (
        "<b>📊 ʜᴇʏ ʙʀᴏ/ꜱɪꜱ,\n\n‼️ ɢᴇᴛ ᴀʟʟ ꜰɪʟᴇꜱ ɪɴ ᴀ ꜱɪɴɢʟᴇ ʟɪɴᴋ ‼️\n\n"
        "⌯ ʏᴏᴜʀ ʟɪɴᴋ ɪꜱ ʀᴇᴀᴅʏ, ᴋɪɴᴅʟʏ ᴄʟɪᴄᴋ ᴏɴ ᴏᴘᴇɴ ʟɪɴᴋ ʙᴜᴛᴛᴏɴ..</b>"
    ),
    "non_short_msg": (
        "⌯ ʏᴏᴜʀ ʟɪɴᴋ ɪꜱ ʀᴇᴀᴅʏ, ᴋɪɴᴅʟʏ ᴄʟɪᴄᴋ ᴏɴ ᴏᴘᴇɴ ʟɪɴᴋ ʙᴜᴛᴛᴏɴ.."
    ),
    "start_msg": (
        "<b>◈ ʜᴇʏ!!, {mention} ~\n\n"
        "<blockquote>ʟᴏᴠᴇ ᴄᴏʀɴ? ɪ ᴀᴍ ᴍᴀᴅᴇ ᴛᴏ ʜᴇʟᴘ ʏᴏᴜ "
        "ᴛᴏ ғɪɴᴅ ᴡʜᴀᴛ ʏᴏᴜ'ʀᴇ ʟᴏᴏᴋɪɴɢ ꜰᴏʀ.</blockquote></b>"
    ),
    "force_msg": (
        "<blockquote>◈ ʜᴇʏ {mention} ×</blockquote>\n\n"
        "<b>ʏᴏᴜʀ ғɪʟᴇ ɪꜱ ʀᴇᴀᴅʏ ‼️ ʟᴏᴏᴋꜱ ʟɪᴋᴇ ʏᴏᴜ ʜᴀᴠᴇɴ'ᴛ "
        "ꜱᴜʙꜱᴄʀɪʙᴇᴅ ᴛᴏ ᴏᴜʀ ᴄʜᴀɴɴᴇʟꜱ ʏᴇᴛ, ꜱᴜʙꜱᴄʀɪʙᴇ ɴᴏᴡ "
        "ᴛᴏ ɢᴇᴛ ʏᴏᴜʀ ғɪʟᴇꜱ.</b>"
    ),
    "fallback_msg": (
        "<b><blockquote>ғᴏʀ ᴍᴏʀᴇ ᴊᴏɪɴ - @AdultsArcBot</blockquote></b>"
    ),
    "about_txt": (
        "<b><i>ᴀʙᴏᴜᴛ ᴜs...\n\n"
        "‣ ᴍᴀᴅᴇ ғᴏʀ : @Adults_Arc\n"
        "‣ ᴏᴡɴᴇʀ : @AdultsArcBot\n"
        "‣ ᴅᴇᴠᴇʟᴏᴘᴇʀ : @Adults_Arc\n\n"
        "ᴀᴅɪᴏs !!</i></b>"
    ),
    "help_txt": (
        "<b>📖 ʜᴇʟᴘ...\n\n"
        "• /start — start the bot\n"
        "• /profile — your premium status and plan\n"
        "• /request &lt;name&gt; — request content (premium only)\n"
        "• /help — this list</b>"
    ),
}

MEDIA_KEYS = ("start_pic", "force_pic", "shortener_pic")
TEXT_KEYS = (
    "start_msg",
    "force_msg",
    "short_msg",
    "non_short_msg",
    "fallback_msg",
    "about_txt",
    "help_txt",
)

# env-variable name for each text/picture setting (no _N suffix — single bot)
_ENV_NAMES = {
    "start_pic":     "START_PIC",
    "force_pic":     "FORCE_PIC",
    "shortener_pic": "SHORTENER_PIC",
    "short_msg":     "SHORT_MSG",
    "non_short_msg": "NON_SHORT_MSG",
    "start_msg":     "START_MSG",
    "force_msg":     "FORCE_MSG",
    "fallback_msg":  "FALLBACK_MSG",
    "about_txt":     "ABOUT_TXT",
    "help_txt":      "HELP_TXT",
}


# ═══════════════════════════════════════════════════════════════════════
#  BOT  — single bot
# ═══════════════════════════════════════════════════════════════════════
BOT_TOKEN  = os.environ.get("TG_BOT_TOKEN", "").strip()
CHANNEL_ID = _int("CHANNEL_ID")

# text / picture settings (env override, else _DEFAULTS)
SETTINGS = {key: os.environ.get(env, _DEFAULTS[key]) for key, env in _ENV_NAMES.items()}

START_PIC     = SETTINGS["start_pic"]
FORCE_PIC     = SETTINGS["force_pic"]
SHORTENER_PIC = SETTINGS["shortener_pic"]
SHORT_MSG     = SETTINGS["short_msg"]
NON_SHORT_MSG = SETTINGS["non_short_msg"]
START_MSG     = SETTINGS["start_msg"]
FORCE_MSG     = SETTINGS["force_msg"]
FALLBACK_MSG  = SETTINGS["fallback_msg"]
ABOUT_TXT     = SETTINGS["about_txt"]
HELP_TXT      = SETTINGS["help_txt"]


# ═══════════════════════════════════════════════════════════════════════
#  SHARED CONFIG
# ═══════════════════════════════════════════════════════════════════════
APP_ID        = _int("APP_ID")
API_HASH      = os.environ.get("API_HASH", "").strip()
IMGBB_API_KEY = os.environ.get("IMGBB_API_KEY", "").strip()

#BASE_URL             = os.environ.get("BASE_URL", "").strip().rstrip("/")
_koyeb = os.environ.get("KOYEB_PUBLIC_DOMAIN", "").strip()
BASE_URL = (os.environ.get("BASE_URL", "").strip() or (f"https://{_koyeb}" if _koyeb else "")).rstrip("/")
TURNSTILE_SITE_KEY   = os.environ.get("TURNSTILE_SITE_KEY", "").strip()
TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY", "").strip()

OWNER         = os.environ.get("OWNER", "AdultsArcBot")
OWNER_ID      = _int("OWNER_ID")
ADMIN_CHANNEL = _int("ADMIN_CHANNEL")

PORT          = os.environ.get("PORT", "5000")
#PING_URL      = os.environ.get("PING_URL", "").strip()   # M4: keep-alive target
DB_URI        = os.environ.get("DATABASE_URL", "").strip()
DB_NAME       = os.environ.get("DATABASE_NAME", "ALYA-ARC")

BAN_SUPPORT    = os.environ.get("BAN_SUPPORT", "https://t.me/AdultsArcBot")
PREM_URL       = os.environ.get("PREM_URL", "https://t.me/AdultsArcBot")
TG_BOT_WORKERS = _int("TG_BOT_WORKERS", 20)

# main.py refuses to start while any of these is empty
REQUIRED_SETTINGS = {
    "APP_ID": APP_ID,
    "API_HASH": API_HASH,
    "OWNER_ID": OWNER_ID,
    "DATABASE_URL": DB_URI,
    "TG_BOT_TOKEN": BOT_TOKEN,
    "CHANNEL_ID": CHANNEL_ID,
}


# ═══════════════════════════════════════════════════════════════════════
#  AUTOFILTER — FILE DB SHARDS  (separate Mongo, sharded file index)
# ═══════════════════════════════════════════════════════════════════════
FILE_URIS = []
for _i in range(1, 11):
    _u = os.environ.get(f"FILE_URI_{_i}", "").strip()
    if _u:
        FILE_URIS.append(_u)

FILE_DB_NAME         = os.environ.get("FILE_DB_NAME", "index_bot").strip()
FILE_COLLECTION_NAME = os.environ.get("FILE_COLLECTION_NAME", "indexed_files").strip()

# ── shard sizing ───────────────────────────────────────────────────────
DB_SIZE_LIMIT_MB    = _int("DB_SIZE_LIMIT_MB", 440)
SIZE_CHECK_INTERVAL = _int("SIZE_CHECK_INTERVAL", 60)

# ── what gets indexed ──────────────────────────────────────────────────
MIN_FILE_SIZE_MB = _int("MIN_FILE_SIZE_MB", 10)
ALLOWED_EXTENSIONS = {
    "mp4", "mkv", "avi", "mov", "wmv", "flv", "webm", "m4v", "mpg", "mpeg",
    "ts", "m2ts", "3gp", "ogv", "vob", "divx", "rmvb",
}
BLOCKED_EXTENSIONS = {
    "aria2", "qb", "!qb", "html", "htm", "jpg", "jpeg", "png", "js", "txt",
    "srt", "nfo", "webp", "m4a", "exe", "iso", "rar", "zip", "inf", "mp3",
    "pdf", "url", "tiff", "tif", "dat", "bundle", "hash", "json", "xml",
    "bin", "ini", "dll", "config", "extension", "extenstion",
}

# ── live indexing ──────────────────────────────────────────────────────
LIVE_GAP_WARN = _int("LIVE_GAP_WARN", 500)


# ═══════════════════════════════════════════════════════════════════════
#  LOGGING
# ═══════════════════════════════════════════════════════════════════════
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s - %(levelname)s] - %(name)s - %(message)s",
    datefmt='%d-%b-%y %H:%M:%S',
    handlers=[logging.StreamHandler()]
)
logging.getLogger("pyrogram").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)
logging.getLogger("aiohttp.access").setLevel(logging.WARNING)


def LOGGER(name: str) -> logging.Logger:
    return logging.getLogger(name)
