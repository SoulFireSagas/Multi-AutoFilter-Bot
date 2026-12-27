# web/route.py
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
from aiohttp import web

from config import TURNSTILE_SITE_KEY, TURNSTILE_SECRET_KEY
from database import gateway

routes = web.RouteTableDef()
TEMPLATES = Path(__file__).parent / "templates"
TOKEN = "{token:[A-Za-z0-9_-]{32}}"
NO_STORE = {"Cache-Control": "no-store"}


@routes.get("/", allow_head=True)
async def home(request):
    return web.FileResponse(TEMPLATES / "home.html")


@routes.get("/g/" + TOKEN)
async def gate_page(request):
    # static page: nothing about the destination is in it
    return web.FileResponse(TEMPLATES / "gate.html", headers=NO_STORE)


@routes.post("/g/" + TOKEN + "/verify")
async def gate_verify(request):
    doc = await gateway.get_live(request.match_info["token"])
    if not doc:
        return web.json_response({"ok": False}, status=410, headers=NO_STORE)
    premium = doc.get("premium_url") or ""
    return web.json_response({
        "ok": True,
        "host": urlsplit(doc["url"]).hostname,
        "site_key": TURNSTILE_SITE_KEY,
        "premium_url": premium if premium.startswith(("https://", "http://", "tg://")) else "",
    }, headers=NO_STORE)


async def _human(response: str, token: str) -> bool:
    if not response:
        return False
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": TURNSTILE_SECRET_KEY, "response": response},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as r:
                data = await r.json()
    except Exception as e:
        print(f"[gateway] siteverify failed: {e}")
        return False
    # cdata ties the Turnstile solve to this one link
    return bool(data.get("success")) and data.get("cdata") == token


@routes.post("/g/" + TOKEN + "/go")
async def gate_go(request):
    token = request.match_info["token"]
    form = await request.post()
    if not await _human(form.get("cf-turnstile-response", ""), token):
        return web.Response(
            status=403, content_type="text/html", headers=NO_STORE,
            text=f'<p>Verification failed. <a href="/g/{token}">Try again</a></p>')
    doc = await gateway.consume(token)
    if not doc:
        return web.Response(status=410, text="This link is already used or expired.")
    raise web.HTTPFound(doc["url"], headers=NO_STORE)
