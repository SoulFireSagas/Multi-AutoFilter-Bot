# plugins/broadcast.py
"""
Broadcast commands + the shared engine.

/broadcast             copy the replied message to every user
/dbroadcast <time>     same, auto-delete after <time>
/pbroadcast            same, and pin it in each chat
"""
import asyncio
from dataclasses import dataclass

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.errors import FloodWait, InputUserDeactivated, UserIsBlocked

from bot import Bot
from config import OWNER_ID
from helper_func import admin, parse_duration, get_exp_time, flood_wait

_RUNNING = False          # a broadcast currently running


@dataclass
class Stats:
    total: int = 0
    sent: int = 0
    blocked: int = 0
    deleted: int = 0
    failed: int = 0


# ═══════════════════════════════════════════════════════════════════════
#  SENDER
# ═══════════════════════════════════════════════════════════════════════
class _Sender:
    """Copies the source message to a user with protect_content."""

    def __init__(self, src: Message):
        self.src = src

    async def __call__(self, bot, uid: int, protect: bool):
        return await self.src.copy(chat_id=uid, protect_content=protect)


# ═══════════════════════════════════════════════════════════════════════
#  ENGINE
# ═══════════════════════════════════════════════════════════════════════
async def _pin(bot, uid, mid):
    for kw in ({"both_sides": True}, {}):
        try:
            return await bot.pin_chat_message(uid, mid, **kw)
        except Exception:
            continue


async def _deliver(bot, uid, send, protect, auto_delete, pin, st: Stats):
    """Send to one user (one FloodWait retry), update stats, run post-actions."""
    for attempt in (1, 2):
        try:
            sent = await send(bot, uid, protect)
            break
        except FloodWait as e:
            if attempt == 2:
                st.failed += 1
                return
            await asyncio.sleep(flood_wait(e))
        except UserIsBlocked:
            await bot.db.del_user(uid)
            st.blocked += 1
            return
        except InputUserDeactivated:
            await bot.db.del_user(uid)
            st.deleted += 1
            return
        except Exception:
            st.failed += 1
            return

    st.sent += 1
    if not sent:
        return
    if pin:
        await _pin(bot, uid, sent.id)
    if auto_delete > 0:
        try:
            await bot.db.add_autodel(uid, [sent.id], auto_delete)
        except Exception:
            pass


async def broadcast_to_bot(bot, sender, *, auto_delete=0, pin=False, on_progress=None) -> Stats:
    users = await bot.db.full_userbase()
    protect = await bot.db.get_protect_content()
    st = Stats(total=len(users))
    for idx, uid in enumerate(users, 1):
        await _deliver(bot, uid, sender, protect, auto_delete, pin, st)
        if on_progress and (idx % 25 == 0 or idx == st.total):
            await on_progress(st, idx)
        await asyncio.sleep(0.05)
    return st


def _detail(title, st: Stats, idx=None):
    prog = f"• Progress: <code>{idx}/{st.total}</code>\n" if idx else f"• Total Users: <code>{st.total}</code>\n"
    return (
        f"<b>{title}</b>\n\n{prog}"
        f"• Sent: <code>{st.sent}</code>\n"
        f"• Blocked (removed): <code>{st.blocked}</code>\n"
        f"• Deleted accts (removed): <code>{st.deleted}</code>\n"
        f"• Failed: <code>{st.failed}</code>"
    )


async def _edit(status, text):
    try:
        await status.edit_text(text)
    except Exception:
        pass


async def run_broadcast(bot, message: Message, src: Message,
                        *, auto_delete=0, pin=False):
    global _RUNNING
    if _RUNNING:
        return await message.reply_text(
            "<b>⏳ A broadcast is already running. Wait for it to finish.</b>", quote=True)
    _RUNNING = True

    try:
        status = await message.reply_text(
            "<b>📣 Broadcasting started</b>", quote=True)

        sender = _Sender(src)

        async def progress(st, idx):
            await _edit(status, _detail("📣 Broadcasting", st, idx))

        try:
            st = await broadcast_to_bot(bot, sender, auto_delete=auto_delete,
                                        pin=pin, on_progress=progress)
        except Exception as e:
            await _edit(status, f"<b>❌ Broadcast failed</b>\n\n<code>{e}</code>")
            return

        extra = ""
        if auto_delete > 0:
            extra += f"\n• Auto-Delete: <code>{get_exp_time(auto_delete)}</code> (persisted)"
        if pin:
            extra += "\n• Pinned: <code>Yes</code>"
        await _edit(status, _detail("✅ Broadcast Completed", st) + extra)
    finally:
        _RUNNING = False


async def get_reply_and_delay(message: Message, need_delay: bool):
    """Validate command input. -> (reply_msg, delay_seconds) or None (error already sent)."""
    cmd = message.command[0]
    if not message.reply_to_message:
        hint = f"\nExample: <code>/{cmd} 60</code> or <code>/{cmd} 10m</code>" if need_delay else ""
        await message.reply_text(f"<b>❌ Reply to the message you want to broadcast.</b>{hint}", quote=True)
        return None
    if not need_delay:
        return message.reply_to_message, 0
    sec = parse_duration(message.command[1]) if len(message.command) > 1 else None
    if not sec or sec <= 0:
        await message.reply_text(
            f"<b>❌ Invalid duration.</b> Example: <code>/{cmd} 120</code> or <code>/{cmd} 10m</code>",
            quote=True)
        return None
    return message.reply_to_message, int(sec)


# ═══════════════════════════════════════════════════════════════════════
#  COMMANDS  (one handler, behaviour from a table)
# ═══════════════════════════════════════════════════════════════════════
_MODES = {                      # command -> (needs duration, pin)
    "broadcast":  (False, False),
    "dbroadcast": (True,  False),
    "pbroadcast": (False, True),
}


@Bot.on_message(filters.command(list(_MODES)) & filters.private & admin)
async def broadcast_cmd(client, message: Message):
    need_delay, pin = _MODES[message.command[0].lower()]

    got = await get_reply_and_delay(message, need_delay)
    if not got:
        return
    src, delay = got
    await run_broadcast(client, message, src, auto_delete=delay, pin=pin)
