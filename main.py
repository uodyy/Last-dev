import discord
import os
import alive
import asyncio
import datetime
import time
import logging
from discord.ext import tasks

# ══════════════════════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════════════════════

APPLICATION_ID = 1519964848467873812

ACTIVITY_TYPE  = "streaming"
STREAM_URL     = "https://twitch.tv/termux"
STATUS_NAME    = "Termux"

DETAILS        = "Coding in terminal"
STATE          = "Termux - Terminal Emulator"

# Your custom Termux logo, served from Flask memory at /logo
# Domain is read from Replit's env — no static folder URL involved
_domain = os.environ.get("REPLIT_DEV_DOMAIN", "")
TERMUX_LOGO_URL = f"https://{_domain}/logo" if _domain else ""

LARGE_TEXT     = "Eyad is modifying the code"
SMALL_IMAGE    = None
SMALL_TEXT     = None

CHECK_INTERVAL = 30          # Refresh every 30 s to prevent disappearing

# ══════════════════════════════════════════════════════════════

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

_START_DT = datetime.datetime.fromtimestamp(int(time.time()), tz=datetime.timezone.utc)

TYPE_MAP = {
    "streaming": discord.ActivityType.streaming,
}

# Will be set once in on_ready after Discord proxies the public URL
_large_image: str = "1000029619yo"   # asset-key fallback


def build_activity() -> discord.Activity:
    return discord.Activity(
        application_id = APPLICATION_ID,
        type           = TYPE_MAP[ACTIVITY_TYPE],
        name           = STATUS_NAME,
        url            = STREAM_URL if ACTIVITY_TYPE == "streaming" else None,
        details        = DETAILS,
        state          = STATE,
        timestamps     = discord.ActivityTimestamps(start=_START_DT),
        assets         = discord.ActivityAssets(
            large_image = _large_image,
            large_text  = LARGE_TEXT,
            small_image = SMALL_IMAGE,
            small_text  = SMALL_TEXT,
        ),
    )


client = discord.Client()


@client.event
async def on_ready():
    global _large_image

    log.info(f"Logged in as : {client.user}")
    log.info(f"Application  : {APPLICATION_ID}")

    # Proxy your custom logo (served from Flask memory) through Discord's CDN once.
    try:
        proxied = await client.proxy_external_application_assets(
            APPLICATION_ID, TERMUX_LOGO_URL
        )
        if proxied:
            _large_image = proxied[0]
            log.info(f"Image proxied : {_large_image}")
        else:
            log.warning("Proxy returned empty — using asset-key fallback.")
    except Exception as exc:
        log.warning(f"Image proxy failed ({exc}) — using asset-key fallback.")

    await client.change_presence(activity=build_activity())
    log.info("Presence applied:")
    log.info(f"  type    : {ACTIVITY_TYPE}")
    log.info(f"  details : {DETAILS}")
    log.info(f"  state   : {STATE}")
    log.info(f"  image   : {_large_image}")
    log.info(f"  timer   : {_START_DT.isoformat()}")

    if not health_check.is_running():
        health_check.start()


@client.event
async def on_resumed():
    log.info("Session resumed — re-applying presence...")
    await client.change_presence(activity=build_activity())


@client.event
async def on_disconnect():
    log.warning("Disconnected from Discord.")


@tasks.loop(seconds=CHECK_INTERVAL)
async def health_check():
    if client.is_closed() or not client.is_ready():
        log.warning("Health check: client not ready, skipping.")
        return
    try:
        await client.change_presence(activity=build_activity())
        elapsed = int(time.time()) - int(_START_DT.timestamp())
        log.info(f"Health check OK — uptime {elapsed}s")
    except Exception as exc:
        log.error(f"Health check failed: {exc}")


@health_check.before_loop
async def before_health_check():
    await client.wait_until_ready()


# ── Keep-alive web server (port 5000) ──────────────────────────
alive.alive()

token = os.getenv("TOKEN")
if not token:
    raise RuntimeError("TOKEN environment variable is not set. Add it in the Secrets panel.")


async def main():
    async with client:
        await client.start(token)


log.info("Starting Termux rich presence bot...")
asyncio.run(main())
