# main.py
import signal
import asyncio
import aiohttp
from aiohttp import web
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from pyrogram.errors import FloodWait

from config import (
    PORT, REQUIRED_SETTINGS, LOGGER,
    BOT_TOKEN, CHANNEL_ID,
)
from bot import Bot
from database.mongo import get_client, close_client
from web.route import routes
from helper_func import flood_wait


_log = LOGGER("main")

MAX_DELETE_RETRIES = 2  # first normal try. if that was not working it tries 2 times. still doesn't work it ignores and deletes the doc


def _listen_port() -> int:
    try:
        val = int(str(PORT).strip())
        return val if val > 0 else 8080
    except (TypeError, ValueError):
        return 8080


async def _requeue(b, batch):
    attempts = batch.get("attempts", 0) + 1
    if attempts > MAX_DELETE_RETRIES:
        _log.warning(f"giving up delete for chat {batch['chat_id']}")
        return
    try:
        await b.db.add_autodel(batch["chat_id"], batch["ids"], 60, attempts)
    except Exception as e:
        _log.warning(f"requeue failed: {e}")


async def _autodel_worker(bot: Bot, stop_event: asyncio.Event):
    """Processes persisted auto-delete batches every 5s."""
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=5)
            break
        except asyncio.TimeoutError:
            pass

        try:
            due_batches = await bot.db.pop_due_autodel(limit=50)
            for batch in due_batches:
                chat_id = batch.get("chat_id")
                msg_ids = batch.get("ids") or []
                if not chat_id or not msg_ids:
                    continue
                try:
                    await bot.delete_messages(chat_id=chat_id, message_ids=msg_ids)
                except FloodWait as e:
                    await asyncio.sleep(flood_wait(e))
                    try:
                        await bot.delete_messages(chat_id=chat_id, message_ids=msg_ids)
                    except Exception:
                        await _requeue(bot, batch)
                except Exception:
                    await _requeue(bot, batch)
        except Exception as e:
            _log.warning(f"autodel tick error: {e}")


#async def _ping_worker(stop_event: asyncio.Event):
#    """M4: keeps free hosts awake by pinging PING_URL every 4 minutes."""
#    if not PING_URL:
#        return
#    async with aiohttp.ClientSession() as session:
#        while not stop_event.is_set():
#            try:
#                async with session.get(
#                    PING_URL, timeout=aiohttp.ClientTimeout(total=15)
#                ) as resp:
#                    _log.info(f"ping {PING_URL} -> {resp.status}")
#            except Exception as e:
#                _log.warning(f"ping error: {e}")
#            try:
#                await asyncio.wait_for(stop_event.wait(), timeout=240)
#            except asyncio.TimeoutError:
#                pass


async def _premium_cleanup_worker(bot: Bot, stop_event: asyncio.Event):
    """M5: removes expired premium rows every 30 minutes."""
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=1800)
            break
        except asyncio.TimeoutError:
            pass
        try:
            await bot.prem.remove_expired_users()
        except Exception as e:
            _log.warning(f"premium cleanup error: {e}")


async def main():
    missing = [k for k, v in REQUIRED_SETTINGS.items() if not v]
    if missing:
        _log.error(f"Missing required environment variables: {', '.join(missing)}")
        return

    # Shared Mongo client check
    get_client()

    bot = Bot()
    try:
        await bot.start()
    except Exception as e:
        _log.error(f"Failed to start bot: {e}")
        try:
            await bot.stop()
        except Exception:
            pass
        close_client()
        return

    # Start HTTP health server
    port = _listen_port()
    app = web.Application()
    app.add_routes(routes)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    _log.info(f"HTTP server listening on 0.0.0.0:{port}")

    # Scheduler for anything that wants it (premium cleanup also runs as a task)
    scheduler = AsyncIOScheduler()
    scheduler.start()

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    tasks = [
        asyncio.create_task(_autodel_worker(bot, stop_event)),
        asyncio.create_task(_premium_cleanup_worker(bot, stop_event)),
        #asyncio.create_task(_ping_worker(stop_event)),
    ]

    try:
        await stop_event.wait()
    finally:
        _log.info("Shutting down...")
        stop_event.set()

        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

        try:
            scheduler.shutdown(wait=False)
        except Exception:
            pass

        try:
            await bot.stop()
        except Exception as e:
            _log.warning(f"stop error: {e}")

        try:
            await runner.cleanup()
        except Exception:
            pass

        close_client()
        _log.info("Shutdown complete.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
