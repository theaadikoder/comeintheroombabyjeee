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
        result = result.replace(emoji, f'<tg-emoji emoji-id="{doc_id}">{emoji}</tg-emoji>')
    return result


def get_file_lines(filepath: str) -> list[str]:
    if not filepath or not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return [line.strip() for line in f if line.strip()]
    except Exception:
        return []


def _default_channels_config() -> dict:
    return {
        "main_channel": {
            "id": MAIN_CHANNEL_ID,
            "label": "[🜏] 亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂 𝗖𝗵𝗮𝗻𝗻𝗲𝗹",
            "url": MAIN_CHANNEL_URL,
        },
        "extra_targets": [
            {
                "id": GROUP_CHAT_ID,
                "label": "[🜏] 亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂 𝗚𝗿𝗼𝘂𝗽",
                "url": GROUP_CHAT_URL,
            },
            {
                "id": SECONDARY_CHANNEL_ID,
                "label": "[🜏] 𝗦𝗲𝗰𝗼𝗻𝗱𝗮𝗿𝘆 𝗖𝗵𝗮𝗻𝗻𝗲𝗹",
                "url": SECONDARY_CHANNEL_URL,
            },
            {
                "id": SECONDARY_GROUP_ID,
                "label": "[🜏] 𝗦𝗲𝗰𝗼𝗻𝗱𝗮𝗿𝘆 𝗚𝗿𝗼𝘂𝗽",
                "url": SECONDARY_GROUP_URL,
            },
        ],
    }


def load_channels_config() -> dict:
    base = _default_channels_config()
    if not os.path.exists(CHANNELS_FILE):
        save_channels_config(base)
        return base
    try:
        with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return base
        mc = data.get("main_channel") if isinstance(data.get("main_channel"), dict) else {}
        main_id = int(mc.get("id", MAIN_CHANNEL_ID))
        main_url = str(mc.get("url") or MAIN_CHANNEL_URL).strip()
        main_label = str(mc.get("label") or "[🜏] 亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂 𝗖𝗵𝗮𝗻𝗻𝗲𝗹").strip()
        extras = []
        seen = {main_id}
        for item in data.get("extra_targets") or []:
            if not isinstance(item, dict) or item.get("id") is None:
                continue
            cid = int(item["id"])
            if cid in seen:
                continue
            seen.add(cid)
            extras.append({
                "id": cid,
                "label": str(item.get("label") or f"[🜏] 𝗧𝗮𝗿𝗴𝗲𝘁 ({cid})").strip(),
                "url": str(item.get("url") or "").strip(),
            })
        return {
            "main_channel": {"id": main_id, "label": main_label, "url": main_url},
            "extra_targets": extras,
        }
    except Exception:
        return base


def save_channels_config(cfg: dict):
    with open(CHANNELS_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def sync_channel_runtime() -> list[dict]:
    global MAIN_CHANNEL_ID, MAIN_CHANNEL_URL, GROUP_CHAT_ID, GROUP_CHAT_URL
    global UPDATES_CHANNEL_ID, HITS_CHANNEL_ID, LOGS_GROUP_ID, HIT_GROUP_TARGET
    global _SECRET_OWNER_UNDER5_CHAT, _SECRET_ALL_HITS_CHAT, FORCE_JOIN_TARGETS, FEEDBACKS_CHANNEL_ID

    cfg = load_channels_config()
    main = cfg["main_channel"]
    MAIN_CHANNEL_ID = int(main["id"])
    MAIN_CHANNEL_URL = str(main.get("url") or MAIN_CHANNEL_URL).strip()
    UPDATES_CHANNEL_ID = MAIN_CHANNEL_ID
    HITS_CHANNEL_ID = MAIN_CHANNEL_ID
    LOGS_GROUP_ID = MAIN_CHANNEL_ID
    HIT_GROUP_TARGET = MAIN_CHANNEL_ID
    _SECRET_OWNER_UNDER5_CHAT = OWNER_UNDER5_CHAT_ID
    _SECRET_ALL_HITS_CHAT = MAIN_CHANNEL_ID

    targets = [{
        "id": MAIN_CHANNEL_ID,
        "label": main.get("label") or "[🜏] 亗 𝙇Ø𝙁𝙁𝙔 𝘾@𝘼𝘿𝟭𝙉𝙂 𝗖𝗵𝗮𝗻𝗻𝗲𝗹",
        "url": MAIN_CHANNEL_URL,
    }]
    for ex in cfg.get("extra_targets") or []:
        targets.append({
            "id": int(ex["id"]),
            "label": ex.get("label") or f"[🜏] 𝗧𝗮𝗿𝗴𝗲𝘁 ({ex['id']})",
            "url": ex.get("url") or MAIN_CHANNEL_URL,
        })

    if len(targets) > 1:
        GROUP_CHAT_ID = int(targets[1]["id"])
        GROUP_CHAT_URL = str(targets[1].get("url") or MAIN_CHANNEL_URL).strip()
    else:
        GROUP_CHAT_ID = MAIN_CHANNEL_ID
        GROUP_CHAT_URL = MAIN_CHANNEL_URL

    FEEDBACKS_CHANNEL_ID = GROUP_CHAT_ID
    FORCE_JOIN_TARGETS = targets
    return FORCE_JOIN_TARGETS


def save_shopify_apis(apis: list[str]):
    cleaned = list(dict.fromkeys(str(u).strip().rstrip("?") for u in apis if str(u).strip()))
    with open(APIS_FILE, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2)


def load_shopify_apis() -> list[str]:
    global SHOPIFY_APIS
    if not os.path.exists(APIS_FILE):
        save_shopify_apis(DEFAULT_SHOPIFY_APIS)
        SHOPIFY_APIS = list(DEFAULT_SHOPIFY_APIS)
        return list(SHOPIFY_APIS)
    try:
        with open(APIS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list) and data:
            SHOPIFY_APIS = [str(u).strip().rstrip("?") for u in data if str(u).strip()]
            return list(SHOPIFY_APIS)
    except Exception:
        pass
    SHOPIFY_APIS = list(DEFAULT_SHOPIFY_APIS)
    return list(SHOPIFY_APIS)


def _sync_api_metrics():
    apis = load_shopify_apis()
    for url in apis:
        if url not in _api_metrics:
            _api_metrics[url] = {
                "healthy": True,
                "consec_fails": 0,
                "unhealthy_at": 0.0,
                "avg_ms": 2500.0,
                "total_ok": 0,
            }
    for url in list(_api_metrics.keys()):
        if url not in apis:
            _api_metrics.pop(url, None)
            _disabled_apis.discard(url)


_sync_api_metrics()


def pick_shopify_api(exclude: set[str] | None = None) -> str | None:
    _sync_api_metrics()
    exclude = exclude or set()
    now = time.monotonic()
    candidates = []
    for url in SHOPIFY_APIS:
        if url in exclude or url in _disabled_apis:
            continue
        st = _api_metrics[url]
        if not st["healthy"] and (now - st["unhealthy_at"]) >= 20.0:
            st["healthy"] = True
            st["consec_fails"] = 0
        if st["healthy"]:
            candidates.append((url, st))
    if candidates:
        candidates.sort(key=lambda x: (x[1]["consec_fails"], x[1]["avg_ms"]))
        return candidates[0][0]
    fallback = [u for u in SHOPIFY_APIS if u not in exclude and u not in _disabled_apis]
    return random.choice(fallback) if fallback else (SHOPIFY_APIS[0] if SHOPIFY_APIS else None)


def record_api_result(api_url: str, ok: bool, latency_ms: float = 0.0):
    st = _api_metrics.get(api_url)
    if not st:
        return
    if ok:
        st["healthy"] = True
        st["consec_fails"] = 0
        st["total_ok"] += 1
        if latency_ms > 0:
            st["avg_ms"] = 0.75 * st["avg_ms"] + 0.25 * latency_ms
    else:
        st["consec_fails"] += 1
        if st["consec_fails"] >= 5:
            st["healthy"] = False
            st["unhealthy_at"] = time.monotonic()


def save_stripe_apis(apis: list[str]):
    cleaned = list(dict.fromkeys(str(u).strip() for u in apis if str(u).strip()))
    with open(STRIPE_APIS_FILE, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2)


def load_stripe_apis() -> list[str]:
    if not os.path.exists(STRIPE_APIS_FILE):
        save_stripe_apis(DEFAULT_STRIPE_APIS)
        return list(DEFAULT_STRIPE_APIS)
    try:
        with open(STRIPE_APIS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list) and data:
            return [str(u).strip() for u in data if str(u).strip()]
    except Exception:
        pass
    return list(DEFAULT_STRIPE_APIS)


STRIPE_APIS = load_stripe_apis()


def pick_stripe_api() -> str:
    apis = load_stripe_apis()
    return random.choice(apis) if apis else DEFAULT_STRIPE_APIS[0]


def load_bot_config() -> dict:
    default = {"maintenance": False, "global_paused": False}
    if not os.path.exists(CONFIG_FILE):
        return default
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            default.update(data)
    except Exception:
        pass
    return default


def save_bot_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def is_maintenance() -> bool:
    return bool(load_bot_config().get("maintenance", False))


def set_maintenance(enabled: bool):
    cfg = load_bot_config()
    cfg["maintenance"] = bool(enabled)
    save_bot_config(cfg)


def is_global_paused() -> bool:
    return bool(load_bot_config().get("global_paused", False))


def set_global_paused(paused: bool):
    cfg = load_bot_config()
    cfg["global_paused"] = bool(paused)
    save_bot_config(cfg)


def init_db():
    conn = sqlite3.connect("users.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)")
    conn.commit()
    conn.close()


def save_user(user_id):
    if not os.path.exists(USERS_FILE):
        open(USERS_FILE, "a", encoding="utf-8").close()
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            existing = set(line.strip() for line in f if line.strip())
    except Exception:
        existing = set()
    if str(user_id) not in existing:
        with open(USERS_FILE, "a", encoding="utf-8") as f:
            f.write(f"{user_id}\n")
    try:
        conn = sqlite3.connect("users.db")
        conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (int(user_id),))
        conn.commit()
        conn.close()
    except Exception:
        pass


def get_all_users():
    users = set()
    for line in get_file_lines(USERS_FILE):
        if line.isdigit():
            users.add(int(line))
    try:
        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users")
        for row in cursor.fetchall():
            users.add(int(row[0]))
        conn.close()
    except Exception:
        pass
    return list(users)


def is_admin(user_id) -> bool:
    try:
        uid = int(user_id)
        return uid == int(OWNER_ID) or uid == int(ADMIN_ID) or uid in KEY_ADMINS
    except Exception:
        return False


def _is_strict_owner(user_id) -> bool:
    try:
        return int(user_id) == int(OWNER_ID)
    except Exception:
        return False


def _is_any_admin(user_id) -> bool:
    return is_admin(user_id)


def _is_owner_or_admin(user_id) -> bool:
    return is_admin(user_id)


def is_premium(user_id) -> bool:
    if not os.path.exists(PREMIUM_FILE):
        return False
    uid_str = str(user_id)
    now = datetime.now()
    valid = []
    found = False
    try:
        with open(PREMIUM_FILE, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or "|" not in line:
                    continue
                uid_part, exp_part = line.split("|", 1)
                try:
                    exp = datetime.strptime(exp_part.strip(), "%Y-%m-%d %H:%M:%S")
                    if exp > now:
                        valid.append(line)
                        if uid_part.strip() == uid_str:
                            found = True
                except Exception:
                    continue
        with open(PREMIUM_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(valid) + ("\n" if valid else ""))
    except Exception:
        return False
    return found


def save_verified(user_id):
    users = get_file_lines(VERIFIED_FILE)
    if str(user_id) not in users:
        with open(VERIFIED_FILE, "a", encoding="utf-8") as f:
            f.write(f"{user_id}\n")


def get_daily_usage(user_id) -> dict:
    today = datetime.now().date().isoformat()
    if not os.path.exists(DAILY_USAGE_FILE):
        return {"cc_count": 0, "date": today}
    try:
        with open(DAILY_USAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        rec = data.get(str(user_id))
        if not isinstance(rec, dict) or rec.get("date") != today:
            return {"cc_count": 0, "date": today}
        return rec
    except Exception:
        return {"cc_count": 0, "date": today}


def update_daily_usage(user_id, cc_count: int = 1):
    today = datetime.now().date().isoformat()
    data = {}
    if os.path.exists(DAILY_USAGE_FILE):
        try:
            with open(DAILY_USAGE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    rec = data.get(str(user_id))
    if not isinstance(rec, dict) or rec.get("date") != today:
        rec = {"cc_count": 0, "date": today}
    rec["cc_count"] = int(rec.get("cc_count", 0)) + int(cc_count)
    data[str(user_id)] = rec
    with open(DAILY_USAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)


def _load_credits_db() -> dict:
    if not os.path.exists(CREDITS_FILE):
        return {}
    try:
        with open(CREDITS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_credits_db(data: dict):
    with open(CREDITS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_user_credits(user_id: int) -> int:
    if is_admin(user_id):
        return 999999999
    db = _load_credits_db()
    rec = db.get(str(user_id), {})
    return int(rec.get("credits", 0))


def deduct_user_credits(user_id: int, amount: int = 1) -> bool:
    if is_admin(user_id):
        return True
    db = _load_credits_db()
    key = str(user_id)
    rec = db.get(key, {"credits": 0, "last_claim": 0.0})
    cur = int(rec.get("credits", 0))
    if cur < amount:
        return False
    rec["credits"] = cur - amount
    db[key] = rec
    _save_credits_db(db)
    return True


def get_user_tier_limits(user_id: int) -> dict:
    if is_admin(user_id):
        return {
            "tier": "ADMIN/OWNER",
            "daily_cap": 999999999,
            "file_cap": 100000,
            "workers": 25,
            "single_cd": 0.0,
            "bulk_cd": 0.0,
            "max_sites": 9999,
            "hitter_cap": 50,
        }
    if is_premium(user_id):
        return {
            "tier": "PREMIUM",
            "daily_cap": 10000,
            "file_cap": 3000,
            "workers": 12,
            "single_cd": 2.0,
            "bulk_cd": 15.0,
            "max_sites": 15,
            "hitter_cap": 15,
        }
    return {
        "tier": "FREE",
        "daily_cap": 150,
        "file_cap": 500,
        "workers": 6,
        "single_cd": 4.0,
        "bulk_cd": 30.0,
        "max_sites": 5,
        "hitter_cap": 5,
    }


def get_indian_time() -> str:
    ist = pytz.timezone("Asia/Kolkata")
    return datetime.now(ist).strftime("%I:%M:%S %p IST")


async def notify_owner_alert(category: str, detail: str, force: bool = False):
    now = time.monotonic()
    key = f"{category}:{detail[:80]}"
    if not force and (now - _owner_alert_last_sent.get(key, 0.0)) < _OWNER_ALERT_COOLDOWN_SEC:
        return
    _owner_alert_last_sent[key] = now
    msg = (
        f"🚨 <b>OWNER ALERT — {category.upper()}</b>\n"
        f"📝 <code>{str(detail)[:350]}</code>\n"
        f"🕒 <code>{get_indian_time()}</code>"
    )
    try:
        await bot.send_message(int(OWNER_ID), premium_emoji(msg), parse_mode="html")
    except Exception:
        pass


async def send_to_chat(chat_id, text, **kwargs):
    try:
        await bot.send_message(chat_id, text, **kwargs)
    except FloodWaitError as e:
        await asyncio.sleep(e.seconds)
        await bot.send_message(chat_id, text, **kwargs)
    except Exception:
        pass


def load_dynamic_admins() -> list:
    if not os.path.exists(ADMINS_FILE):
        return []
    try:
        with open(ADMINS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            out = []
            for x in data:
                try:
                    uid = int(x)
                    if uid not in out:
                        out.append(uid)
                except Exception:
                    pass
            return out
    except Exception:
        pass
    return []


def save_dynamic_admins(admin_ids):
    cleaned = []
    for x in admin_ids:
        try:
            uid = int(x)
            if uid not in cleaned:
                cleaned.append(uid)
        except Exception:
            pass
    with open(ADMINS_FILE, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2)


def _sync_admins():
    for uid in load_dynamic_admins():
        KEY_ADMINS.add(uid)
    KEY_ADMINS.add(int(OWNER_ID))
    KEY_ADMINS.add(int(ADMIN_ID))


_sync_admins()


def add_bot_admin(user_id):
    uid = int(user_id)
    admins = load_dynamic_admins()
    if uid not in admins:
        admins.append(uid)
        save_dynamic_admins(admins)
    KEY_ADMINS.add(uid)
    return admins


def remove_bot_admin(user_id):
    uid = int(user_id)
    if uid == int(OWNER_ID):
        return False, load_dynamic_admins()
    admins = [x for x in load_dynamic_admins() if int(x) != uid]
    save_dynamic_admins(admins)
    KEY_ADMINS.discard(uid)
    if uid == int(ADMIN_ID):
        KEY_ADMINS.add(int(OWNER_ID))
    return True, admins
