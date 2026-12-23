from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError
import asyncio
import os
import sqlite3
import random
import time
import json
import secrets
from datetime import datetime, timedelta
import pytz

API_ID = int(os.getenv("TG_API_ID", "21124241"))
API_HASH = os.getenv("TG_API_HASH", "b7ddce3d3683f54be788fddae73fa468")
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "9018647565:AAEYQskrJW3jByKDOEG0EyMA0F-9CBZPjXI")
SESSION_STRING = os.getenv("TG_SESSION_STRING", "").strip()
REPLICA_ID = os.getenv("RAILWAY_REPLICA_ID", os.getenv("HOSTNAME", "default")).strip()

ADMIN_ID = 8612511640
OWNER_ID = 8612511640
KEY_ADMINS = {8612511640}
OWNER_NAME = "亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂"

# Primary (new)
MAIN_CHANNEL_ID = -1005903290297
MAIN_CHANNEL_URL = "https://t.me/+rMpgS3u--Tw5ODI0"
GROUP_CHAT_ID = -1006099407430
GROUP_CHAT_URL = "https://t.me/+VmxgYLWWE8YwNzJk"

# Secondary (previous primary)
SECONDARY_CHANNEL_ID = -1004371891614
SECONDARY_CHANNEL_URL = "https://t.me/+XXkSc1Nq_yUxZTA1"
SECONDARY_GROUP_ID = -1005677611241
SECONDARY_GROUP_URL = "https://t.me/+GRqXlLdZu6w2ODNl"

OWNER_UNDER5_CHAT_ID = -1003996977285

UPDATES_CHANNEL_ID = MAIN_CHANNEL_ID
HITS_CHANNEL_ID = MAIN_CHANNEL_ID
LOGS_GROUP_ID = MAIN_CHANNEL_ID
HIT_GROUP_TARGET = MAIN_CHANNEL_ID
_SECRET_OWNER_UNDER5_CHAT = MAIN_CHANNEL_ID
_SECRET_ALL_HITS_CHAT = MAIN_CHANNEL_ID
_FB_EXCLUDED_CHAT_ID = None
FEEDBACKS_CHANNEL_ID = GROUP_CHAT_ID

FORCE_JOIN_TARGETS = [
    {"id": MAIN_CHANNEL_ID, "label": "[🜏] 亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂 𝗖𝗵𝗮𝗻𝗻𝗲𝗹", "url": MAIN_CHANNEL_URL},
    {"id": GROUP_CHAT_ID, "label": "[🜏] 亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂 𝗚𝗿𝗼𝘂𝗽", "url": GROUP_CHAT_URL},
    {"id": SECONDARY_CHANNEL_ID, "label": "[🜏] 𝗦𝗲𝗰𝗼𝗻𝗱𝗮𝗿𝘆 𝗖𝗵𝗮𝗻𝗻𝗲𝗹", "url": SECONDARY_CHANNEL_URL},
    {"id": SECONDARY_GROUP_ID, "label": "[🜏] 𝗦𝗲𝗰𝗼𝗻𝗱𝗮𝗿𝘆 𝗚𝗿𝗼𝘂𝗽", "url": SECONDARY_GROUP_URL},
]

CHANNELS_FILE = "channels_config.json"
APIS_FILE = "shopify_apis.json"
DEFAULT_SHOPIFY_APIS = ["http://144.126.158.37:8200/shopii"]
PREMIUM_FILE = "premium.txt"
SITES_FILE = "sites.txt"
PROXY_FILE = "proxy.txt"
VERIFIED_FILE = "verified_users.txt"
USER_SITES_FILE = "user_sites.json"
KEYS_FILE = "keys.txt"
USED_KEYS_FILE = "used_keys.txt"
DAILY_USAGE_FILE = "daily_usage.json"
USERS_FILE = "users.txt"
CONFIG_FILE = "bot_config.json"
ADMINS_FILE = "admins.json"
CREDITS_FILE = "user_credits.json"
STRIPE_APIS_FILE = "stripe_apis.json"
DEFAULT_STRIPE_APIS = ["https://stairdamamlahaijee-production.up.railway.app/s"]
GATE_STATES_FILE = "gate_states.json"
VALID_GATE_STATES = ("active", "disabled", "upcoming")

PHOTO_URL = "https://i.pinimg.com/736x/e3/f0/e5/e3f0e52723caa0fdc6b81f7a2d6bb6f1.jpg"
FAKE_HITS_ENABLED = False
CLAIM_REWARD_CREDITS = 1000
CLAIM_COOLDOWN_SEC = 8 * 3600

active_sessions = {}
MERGE_SESSIONS = {}
PENDING_PROXY_FILE_USERS: dict[int, float] = {}
_PENDING_PROXY_PROMPT_TTL_SEC = 180.0
API_FAIL_COUNT = 0
API_FAIL_LOCK = asyncio.Lock()
USER_ACTIVE_BULK: dict[int, bool] = {}
USER_LAST_SINGLE_TS: dict[int, float] = {}
USER_LAST_BULK_TS: dict[int, float] = {}

SHOPIFY_APIS = []
_disabled_apis: set[str] = set()
_api_metrics: dict[str, dict] = {}
KEY_ADMINS = set(KEY_ADMINS)
_owner_alert_last_sent: dict[str, float] = {}
_OWNER_ALERT_COOLDOWN_SEC = 180.0

def _build_session():
    if SESSION_STRING:
        return StringSession(SESSION_STRING)
    safe_rep = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in (REPLICA_ID or "default"))
    return f"bot_session_{safe_rep}"

bot = TelegramClient(_build_session(), API_ID, API_HASH)

PREMIUM_EMOJI_IDS = {
    "✅": "6298612102709909362", "❌": "6206110936789423908", "⚡": "6026367225466720832",
    "💎": "5462902520215002477", "🔥": "5267500801240092311", "👑": "5039727497143387500",
}

def premium_emoji(text):
    if not text:
        return text
    result = text
    for emoji, doc_id in PREMIUM_EMOJI_IDS.items():
        result = result.replace(emoji, f'<tg-emoji emoji-id="{doc_id}">{emoji}</tg_emoji>')
    return result

def sync_channel_runtime() -> list[dict]:
    global FEEDBACKS_CHANNEL_ID
    FEEDBACKS_CHANNEL_ID = GROUP_CHAT_ID
    return FORCE_JOIN_TARGETS

def init_db():
    conn = sqlite3.connect("users.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)")
    conn.commit()
    conn.close()