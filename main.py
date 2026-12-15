#!/usr/bin/env python3
"""
🎄 Новогодний Колпак — v3.1
Telegram-бот + Mini App (веб-панель) в одном сервисе.

Переменные окружения:
  BOT_TOKEN    — токен бота (обязательно)
  DATA_DIR     — папка для menu_data.json
  PORT         — порт веб-сервера
  WEBAPP_URL   — адрес панели (иначе /seturl в боте)
  ADMIN_IDS    — Telegram ID админов через запятую
"""

import os
import json
import hmac
import hashlib
import asyncio
import logging
import time
from datetime import datetime, time as dtime
from urllib.parse import parse_qsl

import aiohttp
from aiohttp import web

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
    MenuButtonWebApp,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from webapp import HTML_PAGE
from recipes import clean_items, find_recipe, item_name, parse_custom_recipe, norm as rnorm

logging.basicConfig(format="%(asctime)s  %(levelname)-8s  %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "")
DATA_DIR = os.environ.get("DATA_DIR", ".")
DATA_FILE = os.path.join(DATA_DIR, "menu_data.json")
PORT = int(os.environ.get("PORT", "8080"))


def _parse_admins() -> set:
    raw = os.environ.get("ADMIN_IDS", "513738383")
    out = set()
    for p in raw.replace(";", ",").split(","):
        p = p.strip()
        if p.isdigit():
            out.add(int(p))
    return out or {513738383}


ADMIN_IDS = _parse_admins()


# ══════════════════════════════════════════════════════════════════════════════
#  ХРАНИЛИЩЕ
# ══════════════════════════════════════════════════════════════════════════════

def default_state() -> dict:
    return {
        "_id": 1,
        "finalized": False,
        "config": {"webapp_url": "", "people": 0, "unmatched": [], "shop_hidden": []},
        "recipes": {},
        "dishes": [],
        "polls": [],
        "menu": [],
        "cats": [],
        "shop": [],
        "roles": [],
        "members": {},
        "money": {
            "total": 0,
            "people": 0,
            "per": 0,
            "booze_pct": 50,     # сколько процентов бюджета уходит на алкоголь
            "deadline": "",
            "paid": [],
            "chat_id": None,
            "remind_time": "",
            "split": False,      # честный делёж: алкоголь только с пьющих
            "nondrink": [],      # кто не пьёт
            "claimed": [],       # сами нажали «я скинул»
            "liars": [],         # сказали, что скинули, а денег нет
        },
    }


def load() -> dict:
    base = default_state()
    if not os.path.exists(DATA_FILE):
        return base
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        logger.warning("Данные повреждены, начинаю с чистого листа")
        return base

    for k, v in base.items():
        data.setdefault(k, v)
    for k, v in base["money"].items():
        data["money"].setdefault(k, v)
    data.setdefault("config", {}).setdefault("webapp_url", "")

    # У записей, созданных до появления флага, его нет. Считаем их участниками,
    # иначе после обновления люди разом пропали бы из всех списков.
    for _entry in (data.get("members") or {}).values():
        if isinstance(_entry, dict):
            _entry.setdefault("active", True)

    # ── миграция: приводим данные к аккуратному виду ──

    # _id
    try:
        data["_id"] = int(data.get("_id", 1))
    except (TypeError, ValueError):
        data["_id"] = 1
    if data["_id"] < 1:
        data["_id"] = 1

    # menu — всегда список строк
    menu = data.get("menu")
    if isinstance(menu, str):
        menu = [menu] if menu.strip() else []
    elif not isinstance(menu, list):
        menu = []
    data["menu"] = [str(x) for x in menu if str(x).strip()]

    # recipes — {блюдо: [продукты]}, старый формат с граммовками схлопываем
    recipes = data.get("recipes")
    if isinstance(recipes, dict):
        fixed = {}
        for key, items in recipes.items():
            cleaned = clean_items(items if isinstance(items, list) else [items])
            if cleaned:
                fixed[str(key)] = cleaned
        data["recipes"] = fixed
    else:
        data["recipes"] = {}

    # dishes
    clean_dishes = []
    for x in data.get("dishes", []):
        if not isinstance(x, dict):
            continue
        nm = x.get("name")
        if not isinstance(nm, str) or not nm.strip():
            continue
        x["name"] = nm.strip()
        try:
            x["id"] = int(x.get("id", 0))
        except (TypeError, ValueError):
            x["id"] = 0
        for f in ("up", "down"):
            vals = x.get(f)
            vals = vals if isinstance(vals, list) else []
            fixed_ids = []
            for u in vals:
                try:
                    fixed_ids.append(int(u))
                except (TypeError, ValueError):
                    continue
            x[f] = fixed_ids
        x["approved"] = bool(x.get("approved"))
        x["author"] = str(x.get("author") or "")
        clean_dishes.append(x)
    data["dishes"] = clean_dishes

    # shop
    clean_shop = []
    for item in data.get("shop", []):
        if not isinstance(item, dict):
            continue
        nm = item.get("name")
        if not isinstance(nm, str) or not nm.strip():
            continue
        item["name"] = nm.strip()
        try:
            item["id"] = int(item.get("id", 0))
        except (TypeError, ValueError):
            item["id"] = 0
        item["auto"] = bool(item.get("auto"))
        item["taken"] = bool(item.get("taken"))
        item["qty"] = "" if item["auto"] else str(item.get("qty") or "")
        item["src"] = str(item.get("src") or "")
        clean_shop.append(item)
    data["shop"] = clean_shop

    # позиции без id получают новый
    used = {x["id"] for x in clean_dishes} | {x["id"] for x in clean_shop}
    for coll in (data["dishes"], data["shop"]):
        for x in coll:
            if x["id"] < 1 or (x["id"] in used and list(coll).count(x) > 1):
                x["id"] = next_id(data)
                used.add(x["id"])

    # config
    cfg = data.setdefault("config", {})
    cfg["unmatched"] = [str(x) for x in (cfg.get("unmatched") or [])]
    cfg["shop_hidden"] = [str(x) for x in (cfg.get("shop_hidden") or [])]

    # миграция ролей: старый формат {"uid": 123} -> {"users": [123]}
    for role in data.get("roles", []):
        if "users" not in role or not isinstance(role.get("users"), list):
            users = []
            legacy = role.pop("uid", None)
            if legacy not in (None, "", 0):
                try:
                    users.append(int(legacy))
                except (TypeError, ValueError):
                    pass
            role["users"] = users
        else:
            cleaned = []
            for u in role["users"]:
                try:
                    ui = int(u)
                except (TypeError, ValueError):
                    continue
                if ui not in cleaned:
                    cleaned.append(ui)
            role["users"] = cleaned
        role.pop("uid", None)

    return data


def save(d: dict) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


def next_id(d: dict) -> int:
    try:
        nid = int(d.get("_id", 1))
    except (TypeError, ValueError):
        nid = 1
    if nid < 1:
        nid = 1
    d["_id"] = nid + 1
    return nid


def public_url() -> str:
    """Адрес панели: env WEBAPP_URL -> Railway -> сохранённый через /seturl."""
    u = os.environ.get("WEBAPP_URL", "").strip()
    if u:
        return u.rstrip("/")
    dom = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "").strip()
    if dom:
        return "https://" + dom.strip("/")
    try:
        saved = (load().get("config") or {}).get("webapp_url", "")
    except Exception:
        saved = ""
    return str(saved).rstrip("/")


# ══════════════════════════════════════════════════════════════════════════════
#  УТИЛИТЫ
# ══════════════════════════════════════════════════════════════════════════════

def remember(d: dict, user, join: bool = False) -> None:
    """
    Запоминаем профиль человека — имя, @ник, аватарку.

    join=False — только кешируем профиль. Так приходит любой /start и просто
    просмотр команд: человек ещё ничего не выбрал, и в списках он не мешает.
    join=True — человек реально участвует: открыл панель, проголосовал,
    записался на роль, сдал деньги. Только тогда он появляется в списках.

    photo_url приходит только в initData из веб-панели — в обычных
    апдейтах бота этого поля нет. Поэтому если аватарки в этот раз
    нет, оставляем ту, что уже лежит.
    """
    uname = f"@{user.username}" if getattr(user, "username", None) else ""
    name = getattr(user, "first_name", None) or "Гость"
    key = str(user.id)
    entry = dict(d["members"].get(key) or {})
    entry["name"] = name
    entry["username"] = uname
    photo = getattr(user, "photo_url", None)
    if photo:
        entry["photo_url"] = str(photo)
    entry.setdefault("photo_url", "")
    if join:
        entry["active"] = True
    entry.setdefault("active", False)
    d["members"][key] = entry


def mark_active(d: dict, uid) -> None:
    """Человек что-то сделал — значит участник, показываем его в списках."""
    entry = d["members"].get(str(uid))
    if isinstance(entry, dict):
        entry["active"] = True


def is_active(d: dict, uid) -> bool:
    """Участник или просто заходил поздороваться."""
    entry = d["members"].get(str(uid))
    if not isinstance(entry, dict):
        return False
    return bool(entry.get("active", True))


def is_hidden(d: dict, uid) -> bool:
    """Человек скрыт из общих списков, но данные его целы."""
    entry = d["members"].get(str(uid))
    return bool(isinstance(entry, dict) and entry.get("hidden"))


def shown_in_lists(entry) -> bool:
    """
    Показывать ли запись в общих списках.

    Гость (запустил бота и ничего не выбрал) и скрытый человек в списках
    не появляются, но из базы не пропадают — админ видит их отдельно.
    """
    if not isinstance(entry, dict):
        return True
    return bool(entry.get("active", True)) and not entry.get("hidden")


def hide_member(d: dict, uid) -> bool:
    """Скрыть человека из общих списков, ничего не стирая."""
    entry = d["members"].get(str(uid))
    if not isinstance(entry, dict):
        return False
    if entry.get("hidden"):
        return False
    entry["hidden"] = True
    return True


def unhide_member(d: dict, uid) -> bool:
    """Вернуть скрытого человека в общий список."""
    entry = d["members"].get(str(uid))
    if not isinstance(entry, dict) or not entry.get("hidden"):
        return False
    entry.pop("hidden", None)
    entry["active"] = True        # если он был ещё и гостем — теперь участник
    return True


def hidden_ids(d: dict) -> list:
    """Кого админ скрыл из общих списков."""
    out = []
    for key, info in d["members"].items():
        if not isinstance(info, dict) or not info.get("hidden"):
            continue
        try:
            out.append(int(key))
        except (TypeError, ValueError):
            continue
    return out


def ghost_ids(d: dict) -> list:
    """Кто лежит в базе, но ничего не выбирал: запустил бота и ушёл."""
    out = []
    for key, info in d["members"].items():
        if isinstance(info, dict):
            if info.get("hidden"):
                continue          # скрытый — он в /hidden, не в гостях
            if info.get("active", True):
                continue
        try:
            out.append(int(key))
        except (TypeError, ValueError):
            continue
    return out


def _int_or_none(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def forget_member(d: dict, uid) -> bool:
    """
    Убираем человека отовсюду: из участников, из денег, из разделов,
    из ролей, из голосований и из «кто что купил».

    Возвращает True, если запись действительно была.
    """
    ui = _int_or_none(uid)
    if ui is None:
        return False
    existed = d["members"].pop(str(ui), None) is not None

    m = d["money"]
    for field in ("paid", "nondrink"):
        m[field] = [u for u in (m.get(field) or []) if _int_or_none(u) != ui]

    for cat in d.get("cats") or []:
        for item in cat.get("items") or []:
            item["users"] = [u for u in (item.get("users") or [])
                             if _int_or_none(u) != ui]

    for role in d.get("roles") or []:
        role["users"] = [u for u in (role.get("users") or [])
                        if _int_or_none(u) != ui]

    for dish in d.get("dishes") or []:
        for field in ("up", "down"):
            dish[field] = [u for u in (dish.get(field) or [])
                           if _int_or_none(u) != ui]

    for item in d.get("shop") or []:
        if _int_or_none(item.get("by")) == ui:
            item["by"] = None

    for poll in d.get("polls") or []:
        opts = poll.get("options") or {}
        for key in list(opts):
            opts[key] = [u for u in (opts[key] or []) if _int_or_none(u) != ui]

    cfg = d.get("config") or {}
    if isinstance(cfg.get("unmatched"), list):
        cfg["unmatched"] = [u for u in cfg["unmatched"] if _int_or_none(u) != ui]

    return existed


def label(d: dict, uid) -> str:
    m = d["members"].get(str(uid))
    if not m:
        return "кто-то"
    return m["username"] or m["name"]


def who_string(d: dict, uids) -> str:
    uids = [u for u in uids if str(u) in d["members"]]
    if not uids:
        return "—"
    return ", ".join(label(d, u) for u in uids)


def is_admin(uid) -> bool:
    try:
        return int(uid) in ADMIN_IDS
    except (TypeError, ValueError):
        return False


def paid_ids(d: dict) -> list:
    out = []
    for u in d["money"]["paid"]:
        try:
            ui = int(u)
        except (TypeError, ValueError):
            continue
        if ui not in out:
            out.append(ui)
    return out


def paid_shown(d: dict) -> list:
    """
    Кто сдал — только те, кто есть в общих списках.

    Скрытый тоже мог сдать, но в общем списке его нет: админ видит его
    статус в разделе «Скрытые», а общая картина остаётся без него.
    """
    liars = liar_ids(d)
    out = []
    for u in paid_ids(d):
        if u in liars:
            continue
        info = d["members"].get(str(u))
        if info is None or shown_in_lists(info):
            out.append(u)
    return out


def _id_list(raw) -> list:
    """Список ID из JSON: без дублей, без мусора."""
    out = []
    for u in raw or []:
        ui = _int_or_none(u)
        if ui is not None and ui not in out:
            out.append(ui)
    return out


def claimed_ids(d: dict) -> list:
    """Кто сам нажал «я скинул» — в отличие от отметки админа."""
    return _id_list(d["money"].get("claimed"))


def liar_ids(d: dict) -> list:
    """Кого поймали: сказал «скинул», а денег не было."""
    return _id_list(d["money"].get("liars"))


def liar_shown(d: dict) -> list:
    """Пиздоболы для общего списка — скрытых и гостей сюда не тащим."""
    out = []
    for u in liar_ids(d):
        info = d["members"].get(str(u))
        if info is None or shown_in_lists(info):
            out.append(u)
    return out


def unpaid_ids(d: dict) -> list:
    paid = paid_ids(d)
    liars = liar_ids(d)
    out = []
    for key, info in d["members"].items():
        if not shown_in_lists(info):
            continue                      # гость или скрытый — не должник
        try:
            ui = int(key)
        except ValueError:
            continue
        if ui not in paid and ui not in liars:
            out.append(ui)                # у пиздоболов своя категория
    return out


def non_drink_ids(m: dict) -> list:
    """Кто отмечен как непьющий — без дублей и мусора."""
    out = []
    for u in m.get("nondrink") or []:
        try:
            ui = int(u)
        except (TypeError, ValueError):
            continue
        if ui not in out:
            out.append(ui)
    return out


def money_rates(m: dict) -> dict:
    """
    Ставки на человека.

    Логика «честного дележа»: бюджет делим пополам — стол и алкоголь.
    Стол платят все, алкоголь только пьющие. Поэтому непьющий платит
    примерно вдвое меньше, а сумма всё равно сходится к общей кассе.

    Включать ничего не надо: как только кто-то отмечен непьющим,
    счёт пересчитывается сам. Нет отмеченных — обычная равная ставка.
    """
    total = int(m.get("total") or 0)
    people = int(m.get("people") or 0)
    per = int(m.get("per") or 0)

    res = {"on": False, "drinkers": people, "nondrinkers": 0,
           "per_drink": per, "per_nodrink": per,
           "food": 0, "booze": 0, "saved": 0}
    if total <= 0 or people <= 0:
        return res

    nd = min(len(non_drink_ids(m)), people)
    res["nondrinkers"] = nd
    res["drinkers"] = people - nd

    # делить нечего: непьющих нет или пьющих вообще нет
    if nd <= 0 or nd >= people:
        return res

    # Доля алкоголя в бюджете. 50% — дефолт: делим пополам. Меньше процент —
    # меньше скидка непьющему и меньше надбавка пьющим.
    try:
        pct = int(m.get("booze_pct", 50))
    except (TypeError, ValueError):
        pct = 50
    pct = max(0, min(100, pct))

    booze = total * pct // 100  # алкоголь — только на пьющих
    food = total - booze        # стол + посуда + бытовуха — на всех
    if booze <= 0:
        return res              # делить нечего: на алкоголь не тратимся

    per_food = -(-food // people)
    per_booze = -(-booze // (people - nd))

    res.update({
        "on": True,
        "food": food,
        "booze": booze,
        "pct": pct,
        "per_drink": per_food + per_booze,
        "per_nodrink": per_food,
        "saved": per_booze,
    })
    return res


def amount_for(m: dict, uid) -> int:
    """Сколько должен конкретный человек с учётом его статуса."""
    r = money_rates(m)
    try:
        ui = int(uid)
    except (TypeError, ValueError):
        return r["per_drink"]
    if r["on"] and ui in non_drink_ids(m):
        return r["per_nodrink"]
    return r["per_drink"]


# ── АВАТАРКИ ─────────────────────────────────────────────────────────────────
# Telegram отдаёт photo_url только для того, кто сам открыл панель. Чтобы фото
# было у всех, бот сам запрашивает его через Bot API и кладёт на диск, а панель
# берёт картинку с нашего же адреса. Токен в ссылку не попадает.

AVATAR_DIR = os.path.join(DATA_DIR, "avatars")
AVATAR_TTL = 7 * 24 * 60 * 60        # когда перезапрашивать фото
AVATAR_MISS_TTL = 6 * 60 * 60        # как долго помним «фото нет»
_avatar_locks: dict = {}


def avatar_sig(uid) -> str:
    """Подпись ссылки, чтобы аватарки нельзя было перебрать по номерам."""
    key = (TOKEN or "local").encode()
    return hmac.new(key, f"ava:{int(uid)}".encode(), hashlib.sha256).hexdigest()[:16]


def avatar_url(uid) -> str:
    try:
        uid = int(uid)
    except (TypeError, ValueError):
        return ""
    return f"/avatar/{uid}?h={avatar_sig(uid)}"


def photo_of(d: dict, uid) -> str:
    """
    Ссылка на аватарку участника.

    Если бот умеет ходить в Telegram — отдаём свой адрес: сервер сам достанет
    фото и закеширует. Без токена остаётся то, что пришло из initData.
    """
    if TOKEN:
        return avatar_url(uid)
    info = d["members"].get(str(uid)) or {}
    return str(info.get("photo_url") or "")


def _avatar_cache(uid: int) -> tuple:
    os.makedirs(AVATAR_DIR, exist_ok=True)
    return (os.path.join(AVATAR_DIR, f"{uid}.img"),
            os.path.join(AVATAR_DIR, f"{uid}.miss"))


async def fetch_avatar_bytes(uid: int):
    """Фото профиля через Bot API. None — если фото нет или Telegram молчит."""
    if not TOKEN:
        return None
    api = f"https://api.telegram.org/bot{TOKEN}"
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as sess:
            async with sess.get(f"{api}/getUserProfilePhotos",
                                params={"user_id": uid, "limit": 1}) as r:
                data = await r.json(content_type=None)
            photos = ((data or {}).get("result") or {}).get("photos") or []
            if not photos:
                return None
            file_id = photos[-1][-1]["file_id"]   # последний размер = самый крупный

            async with sess.get(f"{api}/getFile", params={"file_id": file_id}) as r:
                info = ((await r.json(content_type=None)) or {}).get("result") or {}
            path = info.get("file_path")
            if not path:
                return None

            async with sess.get(f"https://api.telegram.org/file/bot{TOKEN}/{path}") as r:
                if r.status != 200:
                    return None
                blob = await r.read()
            return blob if 0 < len(blob) <= 5 * 1024 * 1024 else None
    except Exception:
        logger.warning("Аватарка %s: не удалось скачать", uid)
        return None


def _image_type(blob: bytes) -> str:
    if blob[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if blob[:4] == b"RIFF":
        return "image/webp"
    return "image/jpeg"


async def handle_avatar(request: web.Request) -> web.Response:
    """Отдаём аватарку: из кеша, иначе качаем у Telegram, иначе 404."""
    try:
        uid = int(request.match_info.get("uid", ""))
    except (TypeError, ValueError):
        raise web.HTTPNotFound()
    if request.query.get("h") != avatar_sig(uid):
        raise web.HTTPForbidden()

    img, miss = _avatar_cache(uid)

    def sent(path):
        with open(path, "rb") as f:
            blob = f.read()
        return web.Response(body=blob, content_type=_image_type(blob),
                            headers={"Cache-Control": "public, max-age=86400"})

    if os.path.exists(img) and time.time() - os.path.getmtime(img) < AVATAR_TTL:
        return sent(img)
    if os.path.exists(miss) and time.time() - os.path.getmtime(miss) < AVATAR_MISS_TTL:
        raise web.HTTPNotFound()

    lock = _avatar_locks.setdefault(uid, asyncio.Lock())
    async with lock:                       # один запрос за раз, без дублей
        if os.path.exists(img) and time.time() - os.path.getmtime(img) < AVATAR_TTL:
            return sent(img)
        blob = await fetch_avatar_bytes(uid)
        if blob:
            tmp = img + ".tmp"
            with open(tmp, "wb") as f:
                f.write(blob)
            os.replace(tmp, img)
            if os.path.exists(miss):
                os.remove(miss)
            return sent(img)
        open(miss, "wb").close()
        raise web.HTTPNotFound()


def members_list(d: dict, nd_ids: list) -> list:
    out = []
    for key, info in d["members"].items():
        if not shown_in_lists(info):
            continue                      # гость или скрытый — не в списке
        try:
            ui = int(key)
        except ValueError:
            continue
        out.append({"id": ui,
                    "name": label(d, ui),
                    "photo": photo_of(d, ui),
                    "nondrink": ui in nd_ids})
    out.sort(key=lambda x: x["name"].lower())
    return out


def parse_deadline(s: str):
    s = (s or "").strip()
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    for fmt in ("%d.%m", "%d/%m"):
        try:
            dt = datetime.strptime(s, fmt).replace(year=datetime.now().year)
            if dt.date() < datetime.now().date():
                dt = dt.replace(year=dt.year + 1)
            return dt
        except ValueError:
            continue
    return None


def days_left(deadline: str) -> str:
    if not deadline:
        return ""
    try:
        dt = datetime.strptime(deadline, "%d.%m.%Y")
    except ValueError:
        return ""
    delta = (dt.date() - datetime.now().date()).days
    if delta > 0:
        return f"⏳ до {deadline} осталось {delta} дн."
    if delta == 0:
        return f"⏳ скинуться нужно СЕГОДНЯ ({deadline})!"
    return f"❗ срок был {deadline} — просрочено на {-delta} дн."


def menu_button_kb(url: str) -> InlineKeyboardMarkup:
    btn = InlineKeyboardButton("🎄 Открыть панель", web_app=WebAppInfo(url=url + "/"))
    return InlineKeyboardMarkup([[btn]])


def money_button_kb() -> InlineKeyboardMarkup:
    btn = InlineKeyboardButton("✅ Я скинул / снять отметку", callback_data="paid_toggle")
    return InlineKeyboardMarkup([[btn]])


def vote_kb(dish: dict) -> InlineKeyboardMarkup:
    up = InlineKeyboardButton(f"👍  {len(dish['up'])}", callback_data=f"up_{dish['id']}")
    dn = InlineKeyboardButton(f"👎  {len(dish['down'])}", callback_data=f"dn_{dish['id']}")
    return InlineKeyboardMarkup([[up, dn]])


def approve_kb(dish: dict) -> InlineKeyboardMarkup:
    yes = InlineKeyboardButton("✅ В меню", callback_data=f"appr_{dish['id']}")
    no = InlineKeyboardButton("❌ Отклонить", callback_data=f"rjct_{dish['id']}")
    return InlineKeyboardMarkup([[yes, no]])


def cat_kb(cat: dict) -> InlineKeyboardMarkup:
    rows, row = [], []
    for i, it in enumerate(cat["items"]):
        row.append(InlineKeyboardButton(
            f"{it['name']} ({len(it['users'])})", callback_data=f"pref:{cat['id']}:{i}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(rows)


def shop_kb(d: dict) -> InlineKeyboardMarkup:
    rows, row = [], []
    for s in d["shop"]:
        mark = "✅" if s["taken"] else "⬜"
        row.append(InlineKeyboardButton(f"{mark} {s['name']}", callback_data=f"shop:{s['id']}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(rows)


def role_kb(d: dict) -> InlineKeyboardMarkup:
    rows = []
    for r in d["roles"]:
        users = role_users(r)
        n = len(users)
        mark = f" ({n})" if n else ""
        rows.append([InlineKeyboardButton(
            f"✋ Записаться: {r['name']}{mark}", callback_data=f"role_take:{r['id']}")])
        if users:
            rows.append([InlineKeyboardButton(
                f"🚪 Выйти: {r['name']}", callback_data=f"role_leave:{r['id']}")])
    return InlineKeyboardMarkup(rows) if rows else InlineKeyboardMarkup([])


# ══════════════════════════════════════════════════════════════════════════════
#  АВТОЗАКУПКИ ПО РЕЦЕПТАМ
# ══════════════════════════════════════════════════════════════════════════════

def recalc_shop(d: dict) -> dict:
    """
    Пересобирает автоматические позиции закупок из утверждённых блюд.
    Только названия продуктов — без граммовок. Ручные позиции не трогает.
    """
    manual = [x for x in d["shop"] if not x.get("auto") and x.get("name")]
    manual_names = {rnorm(x["name"]) for x in manual}
    hidden = {rnorm(x) for x in (d.get("config", {}).get("shop_hidden") or [])}
    old_auto = {rnorm(x["name"]): x for x in d["shop"] if x.get("auto") and x.get("name")}

    agg = {}
    matched, unmatched = [], []

    for dish in d["dishes"]:
        if not dish.get("approved"):
            continue
        items, source = find_recipe(d.get("recipes") or {}, dish["name"])
        if not items:
            unmatched.append(dish["name"])
            continue
        matched.append(f"{dish['name']} → {source}")
        for raw_name in items:
            name = item_name(raw_name)
            if not name:
                continue
            key = rnorm(name)
            e = agg.setdefault(key, {"name": name, "src": set()})
            e["src"].add(dish["name"])

    autos = []
    for key, e in agg.items():
        if key in manual_names or key in hidden:
            continue
        prev = old_auto.get(key)
        autos.append({
            "id": next_id(d),
            "name": e["name"],
            "qty": "",
            "taken": bool(prev and prev.get("taken")),
            "by": prev.get("by") if prev else None,
            "auto": True,
            "src": ", ".join(sorted(e["src"])),
        })

    autos.sort(key=lambda x: str(x.get("name", "")).lower())
    d["shop"] = manual + autos
    d.setdefault("config", {})["unmatched"] = unmatched
    return {"matched": matched, "unmatched": unmatched, "auto": len(autos)}


# ══════════════════════════════════════════════════════════════════════════════
#  СОСТОЯНИЕ ДЛЯ MINI APP
# ══════════════════════════════════════════════════════════════════════════════

def build_state(d: dict, uid: int) -> dict:
    cats = []
    for c in d["cats"]:
        items = []
        for it in c["items"]:
            users = [int(u) for u in it["users"]]
            items.append({
                "name": it["name"],
                "count": len(users),
                "users": [label(d, u) for u in users],
                "mine": uid in users,
            })
        cats.append({"id": c["id"], "name": c["name"], "items": items})

    dishes = []
    for x in d["dishes"]:
        up = [int(u) for u in x["up"]]
        down = [int(u) for u in x["down"]]
        dishes.append({
            "id": x["id"],
            "name": x["name"],
            "up": len(up),
            "down": len(down),
            "approved": x["approved"],
            "author": x.get("author", ""),
            "my_up": uid in up,
            "my_down": uid in down,
        })

    shop = []
    for s in d["shop"]:
        shop.append({
            "id": s["id"],
            "name": s["name"],
            "qty": s.get("qty", ""),
            "taken": s["taken"],
            "by": label(d, s["by"]) if s.get("by") else "",
            "auto": bool(s.get("auto")),
            "src": s.get("src", ""),
        })

    roles = []
    for r in d["roles"]:
        users = [int(u) for u in r.get("users", [])]
        roles.append({
            "id": r["id"],
            "name": r["name"],
            "count": len(users),
            "users": [{"id": u, "name": label(d, u)} for u in users],
            "who": ", ".join(label(d, u) for u in users),
            "mine": uid in users,
        })

    m = d["money"]
    paid = paid_shown(d)
    unpaid = unpaid_ids(d)
    liars = liar_shown(d)
    claimed = claimed_ids(d)
    rates = money_rates(m)
    nd_ids = non_drink_ids(m)

    def payer(u):
        """Строка «кто сдал / не сдал / наебал» — сумма, фото, своя заявка."""
        return {"id": u, "name": label(d, u), "sum": amount_for(m, u),
                "photo": photo_of(d, u), "nd": u in nd_ids,
                "self": u in claimed}

    return {
        "me": {"id": uid, "name": label(d, uid), "admin": is_admin(uid)},
        "finalized": d["finalized"],
        "menu": d["menu"],
        "dishes": dishes,
        "cats": cats,
        "shop": shop,
        "roles": roles,
        "money": {
            "total": m["total"],
            "people": m["people"],
            "per": m["per"],
            "deadline": m["deadline"],
            "deadline_note": days_left(m["deadline"]),
            "paid": [payer(u) for u in paid],
            "unpaid": [payer(u) for u in unpaid],
            "liars": [payer(u) for u in liars],
            "i_paid": uid in paid_ids(d),
            "i_liar": uid in liar_ids(d),
            "remind_time": m.get("remind_time", ""),
            "split": bool(rates["on"]),
            "booze_pct": int(m.get("booze_pct", 50)),
            "my_photo": photo_of(d, uid),
            "drinkers": rates["drinkers"],
            "nondrinkers": rates["nondrinkers"],
            "per_drink": rates["per_drink"],
            "per_nodrink": rates["per_nodrink"],
            "food": rates["food"],
            "booze": rates["booze"],
            "saved": rates["saved"],
            "i_nondrink": uid in nd_ids,
            "my_sum": amount_for(m, uid),
            "member_list": [{**mb, "sum": amount_for(m, mb["id"])}
                            for mb in members_list(d, nd_ids)],
        },
        "members_count": sum(1 for v in d["members"].values()
                             if shown_in_lists(v)),
        "ghosts": len(ghost_ids(d)),
        # список скрытых — только админу, остальным он не нужен
        "hidden": ([{"id": u, "name": label(d, u), "photo": photo_of(d, u),
                     "paid": u in paid_ids(d), "nondrink": u in nd_ids}
                    for u in sorted(hidden_ids(d))] if is_admin(uid) else []),
        "unmatched": d.get("config", {}).get("unmatched", []),
        "recipes": sorted((d.get("recipes") or {}).keys()),
        "shop_hidden": len(d.get("config", {}).get("shop_hidden") or []),
    }


def apply_action(d: dict, uid: int, action: str, p: dict):
    """Успешное действие означает участие — человека показываем в списках."""
    ok, error = _apply_action(d, uid, action, p)
    if ok:
        mark_active(d, uid)
    return ok, error


def _apply_action(d: dict, uid: int, action: str, p: dict):
    """Возвращает (ok, error). Меняет d в памяти."""
    if action == "pref":
        cat = next((c for c in d["cats"] if c["id"] == p.get("cat_id")), None)
        if not cat or not (0 <= int(p.get("idx", -1)) < len(cat["items"])):
            return False, "Раздел не найден"
        item = cat["items"][int(p["idx"])]
        users = [int(u) for u in item["users"]]
        if uid in users:
            users.remove(uid)
        else:
            users.append(uid)
        item["users"] = users
        return True, None

    if action == "vote":
        if d["finalized"]:
            return False, "Меню уже закрыто"
        dish = next((x for x in d["dishes"] if x["id"] == p.get("dish_id")), None)
        if not dish:
            return False, "Блюдо не найдено"
        up = [int(u) for u in dish["up"]]
        down = [int(u) for u in dish["down"]]
        if p.get("dir") == "up":
            if uid in up:
                up.remove(uid)
            else:
                up.append(uid)
                if uid in down:
                    down.remove(uid)
        else:
            if uid in down:
                down.remove(uid)
            else:
                down.append(uid)
                if uid in up:
                    up.remove(uid)
        dish["up"], dish["down"] = up, down
        return True, None

    if action == "approve":
        if not is_admin(uid):
            return False, "Только админ может утверждать блюда"
        dish = next((x for x in d["dishes"] if x["id"] == p.get("dish_id")), None)
        if not dish:
            return False, "Блюдо не найдено"
        if p.get("approve"):
            dish["approved"] = True
            if dish["name"] not in d["menu"]:
                d["menu"].append(dish["name"])
        else:
            dish["approved"] = False
            if dish["name"] in d["menu"]:
                d["menu"].remove(dish["name"])
        recalc_shop(d)
        return True, None

    if action == "finalize":
        if not is_admin(uid):
            return False, "Только админ может закрыть меню"
        if d["finalized"]:
            return False, "Меню уже закрыто"
        if not d["menu"]:
            return False, "Сначала утверди хотя бы одно блюдо"
        d["finalized"] = True
        return True, None

    if action == "unfinalize":
        if not is_admin(uid):
            return False, "Только админ"
        d["finalized"] = False
        return True, None

    if action == "nondrink":
        m = d["money"]
        raw = p.get("user_id")
        try:
            target = int(raw) if raw not in (None, "") else int(uid)
        except (TypeError, ValueError):
            target = int(uid)
        if target != int(uid) and not is_admin(uid):
            return False, "Отмечать других может только админ"

        ids = non_drink_ids(m)
        if target in ids:
            ids.remove(target)
        else:
            ids.append(target)

        people = int(m.get("people") or 0)
        if people and len(ids) >= people:
            return False, (f"Непьющих не может быть больше {people - 1} — "
                           "тогда некому платить за алкоголь")

        m["nondrink"] = ids
        return True, None

    if action == "paid":
        m = d["money"]
        if not m["total"]:
            return False, "Сначала задайте сумму"
        if int(uid) in liar_ids(d):
            return False, ("Тебя отметили как «сказал, что скинул, а денег нет» — "
                           "вернуть в сдавшие может только админ.")
        paid = paid_ids(d)
        claimed = claimed_ids(d)
        if uid in paid:
            paid.remove(uid)              # передумал — снимаем и заявку
            if uid in claimed:
                claimed.remove(uid)
        else:
            paid.append(uid)
            claimed.append(uid)           # «я скинул» — заявка, а не подтверждение
        m["paid"] = paid
        m["claimed"] = claimed
        return True, None

    if action == "paid_set":
        if not is_admin(uid):
            return False, "Отмечать оплату может только админ"
        target = _int_or_none(p.get("user_id"))
        if target is None:
            return False, "Не понял, о ком речь"
        if str(target) not in d["members"]:
            return False, "Такого нет в списке"
        state = str(p.get("state") or "").strip()
        if state not in ("paid", "no", "liar"):
            return False, "Не понял, что отметить"

        m = d["money"]
        paid = [u for u in paid_ids(d) if u != target]
        liars = [u for u in liar_ids(d) if u != target]
        claimed = claimed_ids(d)

        # раз админ отметил деньги — человек точно в деле, даже если
        # до этого только заглядывал в бота
        mark_active(d, target)

        if state == "paid":
            paid.append(target)           # деньги дошли — снимаем любые сомнения
        elif state == "liar":
            liars.append(target)          # своя заявка больше не считается
            if target in claimed:
                claimed.remove(target)
        else:
            if target in claimed:         # админ сказал «не сдал» — заявка не в счёт
                claimed.remove(target)

        m["paid"] = paid
        m["liars"] = liars
        m["claimed"] = claimed
        return True, None

    if action == "member_hide":
        if not is_admin(uid):
            return False, "Скрывать из списка может только админ"
        target = _int_or_none(p.get("user_id"))
        if target is None:
            return False, "Не понял, кого скрывать"
        if target == int(uid):
            return False, "Себя скрыть нельзя"
        if str(target) not in d["members"]:
            return False, "Такого нет в списке"
        if not hide_member(d, target):
            return False, "Он уже скрыт"
        return True, None

    if action == "member_unhide":
        if not is_admin(uid):
            return False, "Возвращать в список может только админ"
        target = _int_or_none(p.get("user_id"))
        if target is None:
            return False, "Не понял, кого возвращать"
        if not unhide_member(d, target):
            return False, "Он не скрыт"
        return True, None

    if action == "member_remove":
        if not is_admin(uid):
            return False, "Убирать из списка может только админ"
        target = _int_or_none(p.get("user_id"))
        if target is None:
            return False, "Не понял, кого убирать"
        if target == int(uid):
            return False, "Себя из списка убрать нельзя"
        if not forget_member(d, target):
            return False, "Такого уже нет в списке"
        return True, None

    if action == "money":
        if not is_admin(uid):
            return False, "Только админ может менять сумму"
        try:
            total = int(float(str(p.get("total", "")).replace(",", ".")))
            people = int(float(str(p.get("people", "")).replace(",", ".")))
        except ValueError:
            return False, "Введи числа: сумму и количество человек"
        if total <= 0 or people <= 0:
            return False, "Сумма и число человек должны быть больше нуля"
        deadline = ""
        raw_dl = str(p.get("deadline", "")).strip()
        if raw_dl:
            dt = parse_deadline(raw_dl)
            if not dt:
                return False, "Не понял дату. Пример: 25.12"
            deadline = dt.strftime("%d.%m.%Y")
        try:
            pct = int(float(str(p.get("booze_pct", d["money"].get("booze_pct", 50))).replace(",", ".")))
        except (TypeError, ValueError):
            pct = int(d["money"].get("booze_pct", 50))
        d["money"].update({
            "total": total,
            "people": people,
            "booze_pct": max(0, min(100, pct)),
            "per": -(-total // people),
            "deadline": deadline,
            "paid": [],
            "claimed": [],
            "liars": [],
            "chat_id": p.get("chat_id") or d["money"].get("chat_id"),
            "remind_time": d["money"].get("remind_time", ""),
        })
        return True, None

    if action == "shop_toggle":
        item = next((s for s in d["shop"] if s["id"] == p.get("id")), None)
        if not item:
            return False, "Пункт не найден"
        item["taken"] = not item["taken"]
        item["by"] = uid if item["taken"] else None
        return True, None

    if action == "shop_add":
        if not is_admin(uid):
            return False, "Только админ может добавлять в список"
        raw = str(p.get("name", "")).strip()
        names = [x.strip() for x in raw.replace("\n", ",").split(",") if x.strip()]
        if not names:
            return False, "Напиши, что купить"
        hidden = d.setdefault("config", {}).setdefault("shop_hidden", [])
        for n in names:
            if any(s["name"].lower() == n.lower() for s in d["shop"]):
                continue
            hidden[:] = [h for h in hidden if rnorm(h) != rnorm(n)]
            d["shop"].append({"id": next_id(d), "name": n, "qty": "", "taken": False,
                              "by": None, "auto": False, "src": ""})
        return True, None

    if action == "role":
        role = next((r for r in d["roles"] if r["id"] == p.get("id")), None)
        if not role:
            return False, "Роль не найдена"
        users = [int(u) for u in role.get("users", [])]
        if uid in users:
            users.remove(uid)
        else:
            users.append(uid)
        role["users"] = users
        role.pop("uid", None)
        return True, None

    if action == "role_kick":
        if not is_admin(uid):
            return False, "Убирать людей из роли может только админ"
        role = next((r for r in d["roles"] if r["id"] == p.get("id")), None)
        if not role:
            return False, "Роль не найдена"
        try:
            target = int(p.get("user_id"))
        except (TypeError, ValueError):
            return False, "Не понял, кого убрать"
        users = [int(u) for u in role.get("users", [])]
        if target not in users:
            return False, "Этого человека нет в роли"
        users.remove(target)
        role["users"] = users
        return True, None

    if action == "shop_edit":
        if not is_admin(uid):
            return False, "Только админ может править список"
        item = next((s for s in d["shop"] if s["id"] == p.get("id")), None)
        if not item:
            return False, "Пункт не найден"
        name = str(p.get("name", "")).strip()
        qty = str(p.get("qty", "")).strip()
        if name:
            item["name"] = name
        item["qty"] = qty
        if item.get("auto"):
            # правка авто-позиции делает её ручной, чтобы пересчёт её не стёр
            item["auto"] = False
            item["src"] = ""
        return True, None

    if action == "shop_remove":
        if not is_admin(uid):
            return False, "Только админ может удалять из списка"
        item = next((s for s in d["shop"] if s["id"] == p.get("id")), None)
        if not item:
            return False, "Пункт не найден"
        if item.get("auto"):
            hidden = d.setdefault("config", {}).setdefault("shop_hidden", [])
            n = rnorm(item["name"])
            if n not in {rnorm(x) for x in hidden}:
                hidden.append(item["name"])
        d["shop"] = [s for s in d["shop"] if s["id"] != p.get("id")]
        return True, None

    if action == "shop_unhide":
        if not is_admin(uid):
            return False, "Только админ"
        d.setdefault("config", {})["shop_hidden"] = []
        recalc_shop(d)
        return True, None

    if action == "recalc":
        if not is_admin(uid):
            return False, "Пересчитывать может только админ"
        recalc_shop(d)
        return True, None

    if action == "recipe_set":
        if not is_admin(uid):
            return False, "Только админ"
        dish_name = str(p.get("dish", "")).strip()
        raw = str(p.get("items", "")).strip()
        if not dish_name or not raw:
            return False, "Нужно название блюда и ингредиенты"
        items = parse_custom_recipe(raw)
        if not items:
            return False, "Не разобрал продукты. Пример: Мука | Молоко | Яйца"
        d.setdefault("recipes", {})[dish_name] = items
        recalc_shop(d)
        return True, None

    return False, "Неизвестное действие"


# ══════════════════════════════════════════════════════════════════════════════
#  ПРОВЕРКА initData
# ══════════════════════════════════════════════════════════════════════════════

def check_init_data(init_data: str):
    if not init_data or not TOKEN:
        return None
    try:
        pairs = parse_qsl(init_data, strict_parsing=True)
    except ValueError:
        return None
    data = dict(pairs)
    received = data.pop("hash", "")
    if not received:
        return None

    dcs = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, received):
        logger.warning("initData: подпись не совпала")
        return None

    try:
        auth_date = int(data.get("auth_date", "0"))
    except ValueError:
        auth_date = 0
    if auth_date and (datetime.now().timestamp() - auth_date) > 86400:
        logger.warning("initData: устарела")
        return None

    try:
        return json.loads(data.get("user", "{}")) or None
    except json.JSONDecodeError:
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  ВЕБ-СЕРВЕР
# ══════════════════════════════════════════════════════════════════════════════

async def handle_index(request: web.Request) -> web.Response:
    return web.Response(text=HTML_PAGE, content_type="text/html", charset="utf-8",
                        headers={"Cache-Control": "no-cache"})


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def _auth(request: web.Request):
    try:
        body = await request.json()
    except (json.JSONDecodeError, ValueError):
        return None, web.json_response({"ok": False, "error": "Плохой запрос"}, status=400)
    user = check_init_data(str(body.get("initData", "")))
    if not user:
        return None, web.json_response(
            {"ok": False, "error": "Открой панель кнопкой в боте"}, status=401)
    return (body, user), None


def _as_user(user):
    return type("U", (), {
        "id": user["id"],
        "first_name": user.get("first_name"),
        "username": user.get("username"),
        "photo_url": user.get("photo_url"),
    })()


async def handle_state(request: web.Request) -> web.Response:
    parsed, err = await _auth(request)
    if err:
        return err
    body, user = parsed

    try:
        d = load()
        remember(d, _as_user(user), join=True)   # открыл панель — он участник
        save(d)
        return web.json_response({"ok": True, "state": build_state(d, int(user["id"]))})
    except Exception as e:
        logger.exception("Ошибка в /api/state")
        return web.json_response({"ok": False, "error": f"Ошибка данных: {e}"}, status=200)


async def handle_action(request: web.Request) -> web.Response:
    parsed, err = await _auth(request)
    if err:
        return err
    body, user = parsed

    uid = int(user["id"])

    try:
        d = load()
        remember(d, _as_user(user), join=True)

        payload = body.get("payload") or {}
        if not isinstance(payload, dict):
            payload = {}

        ok, error = apply_action(d, uid, str(body.get("action", "")), payload)
        save(d)
        state = build_state(d, uid)
        return web.json_response({"ok": ok, "error": error, "state": state})

    except Exception as e:
        logger.exception("Ошибка в /api/action action=%r", body.get("action"))
        # пытаемся отдать хотя бы состояние, чтобы панель не развалилась
        state = None
        try:
            state = build_state(load(), uid)
        except Exception:
            pass
        return web.json_response(
            {"ok": False, "error": f"{type(e).__name__}: {e}", "state": state},
            status=200)


def build_web_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/health", handle_health)
    app.router.add_post("/api/state", handle_state)
    app.router.add_post("/api/action", handle_action)
    app.router.add_get("/avatar/{uid}", handle_avatar)
    return app


# ══════════════════════════════════════════════════════════════════════════════
#  БОТ
# ══════════════════════════════════════════════════════════════════════════════

HELP = """🎄 ЧТО УМЕЕТ БОТ

Панель: /app
Задать адрес панели: /seturl https://...

🍽 БЛЮДА
/suggest Оливье — предложить блюдо
/list — все блюда с кнопками 👍/👎
/approve — утвердить блюда (админ)
/menu — текущее меню
/finalize — закрыть меню (админ)
/poll Картошка | Пюре | Отварная — опрос

🍖 РАЗДЕЛЫ «КТО ЧТО БУДЕТ»
/cat Мясо | Курица | Свинина
/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью
/cats — все разделы с кнопками
/who — кто что выбрал

💰 ДЕНЬГИ
/money 5000 8 25.12 — всего, человек, срок (админ)
/money 48000 16 31.12 30 — 4-е число: сколько % бюджета на алкоголь
/money — кто сдал, кто нет
/paid @имя — отметить, что скинул (админ)
/liar @имя — сказал «скинул», а денег нет (админ)
/unpaid @имя — снять отметку об оплате (админ)
/nondrink — отметить себя непьющим (ставка вдвое меньше)
/nondrink @user — отметить другого (админ)
(делёж включается сам, как только есть отметка)
/calc 5000/8 — калькулятор
/remind — напомнить должникам
/auto 20:00 — ежедневное напоминание
/auto off — выключить

🛒 ЗАКУПКИ
Утвердил блюдо (/approve) — продукты добавились сами
/shop — список с галочками
/recalc — пересчитать заново
/recipe Блюдо | Продукт | Продукт — свой рецепт
/buy Мангал, Уголь — добавить вручную
/restore — вернуть удалённые авто-позиции
/shopclear — убрать отмеченное

🧹 РОЛИ
/roles Уборка у Казаха | Закупка еды | Готовка | Мангал
/roles — список с кнопками «Записаться» / «Выйти»
(в одну роль могут записаться несколько человек)

👥 СПИСОК УЧАСТНИКОВ
/hide @имя — скрыть из списка, данные сохранятся (админ)
/hidden — скрытые, вернуть одним нажатием (админ)
/unhide @имя — вернуть обратно (админ)
/kick @имя — удалить совсем, уже не вернуть (админ)
/ghosts — кто только запускал бота (админ)

🗑 /reset да — сбросить ВСЁ"""


async def install_menu_button(bot, url: str) -> bool:
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="Меню", web_app=WebAppInfo(url=url + "/")))
        print(f"✅ Кнопка меню установлена: {url}/")
        return True
    except Exception as e:
        print(f"❌ Не смог поставить кнопку меню: {e}")
        return False


async def cmd_start(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    save(d)
    await update.message.reply_text("🎄 Привет! Помогу согласовать новогодний стол.\n\n" + HELP)


async def cmd_help(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP)


async def cmd_app(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    url = public_url()
    if not url:
        await update.message.reply_text(
            "Не знаю адрес панели.\n\nАдмин, задай один раз:\n"
            "/seturl https://твой-домен.up.railway.app")
        return
    await install_menu_button(ctx.application.bot, url)
    await update.message.reply_text("Жми кнопку 👇", reply_markup=menu_button_kb(url))


async def cmd_seturl(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Адрес может задать только админ.")
        return

    raw = " ".join(ctx.args).strip()
    if not raw:
        save(d)
        await update.message.reply_text(
            f"Текущий адрес: {public_url() or 'не задан'}\n\n"
            "Задать:\n/seturl https://newyearbot-production-1f671d82.up.railway.app")
        return

    url = raw.rstrip("/")
    if not url.startswith("https://"):
        save(d)
        await update.message.reply_text(
            "Нужен адрес с https:// — по http Telegram панель не откроет.")
        return

    d.setdefault("config", {})["webapp_url"] = url
    save(d)

    ok = await install_menu_button(ctx.application.bot, url)
    if ok:
        await update.message.reply_text(
            f"✅ Адрес сохранён: {url}\n\n"
            "Кнопка «Меню» должна появиться слева от поля ввода. "
            "Если не видно — закрой чат с ботом и открой заново.\n\n"
            "Или жми сюда:",
            reply_markup=menu_button_kb(url))
    else:
        await update.message.reply_text(
            f"Адрес сохранён: {url}\n"
            "Кнопку в меню поставить не удалось, но эта кнопка работает всегда:",
            reply_markup=menu_button_kb(url))


# ── блюда ─────────────────────────────────────────────────────────────────────

def dish_text(dish: dict) -> str:
    mark = "✅" if dish["approved"] else "🔲"
    return (f"{mark} {dish['name']}\n"
            f"👍 {len(dish['up'])}   👎 {len(dish['down'])}\n"
            f"предложил: {dish.get('author', '')}")


def approved_line(dish: dict) -> str:
    return f"✅ {dish['name']} — 👍 {len(dish['up'])}"


async def cmd_suggest(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    if d["finalized"]:
        save(d)
        await update.message.reply_text("🏁 Меню уже закрыто, новые предложения не принимаются.")
        return

    name = " ".join(ctx.args).strip()
    if not name:
        save(d)
        await update.message.reply_text("Укажи название:\n/suggest Салат Оливье")
        return
    if any(x["name"].lower() == name.lower() for x in d["dishes"]):
        save(d)
        await update.message.reply_text(f"«{name}» уже есть в списке!")
        return

    d["dishes"].append({
        "id": next_id(d),
        "name": name,
        "author": label(d, update.effective_user.id),
        "up": [],
        "down": [],
        "approved": False,
    })
    save(d)
    await update.message.reply_text(f"✅ Добавлено: {name}\nСмотреть: /list")


async def cmd_list(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["dishes"]:
        await update.message.reply_text("Пока нет предложений.\n\nДобавь первым: /suggest Оливье")
        return

    approved = [x for x in d["dishes"] if x["approved"]]
    pending = [x for x in d["dishes"] if not x["approved"]]

    if approved:
        await update.message.reply_text(f"✅ УТВЕРЖДЕНО ({len(approved)}):")
        for dish in approved:
            kb = None if d["finalized"] else vote_kb(dish)
            await update.message.reply_text(dish_text(dish), reply_markup=kb)

    if not pending:
        if approved:
            await update.message.reply_text(
                "Больше предложений нет — всё разобрано 🎉\n\nМеню: /menu")
        else:
            await update.message.reply_text("Пока нет предложений.")
        return

    await update.message.reply_text(f"🔲 ПРЕДЛОЖЕНИЯ ({len(pending)}):")
    for dish in pending:
        kb = None if d["finalized"] else vote_kb(dish)
        await update.message.reply_text(dish_text(dish), reply_markup=kb)


async def cmd_poll(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    if d["finalized"]:
        save(d)
        await update.message.reply_text("🏁 Меню закрыто.")
        return

    parts = [p.strip() for p in " ".join(ctx.args).split("|") if p.strip()]
    if len(parts) < 3:
        save(d)
        await update.message.reply_text(
            "Формат: /poll Вопрос | Вариант 1 | Вариант 2\n\n"
            "Пример:\n/poll Картошка | Пюре | Отварная | Запечённая")
        return

    question, options = parts[0], parts[1:]
    poll_id = next_id(d)
    d["polls"].append({
        "id": poll_id,
        "question": question,
        "options": {opt: [] for opt in options},
        "author": label(d, update.effective_user.id),
        "chat_id": update.effective_chat.id,
        "msg_id": None,
    })
    save(d)

    rows = []
    for i, opt in enumerate(options):
        rows.append([InlineKeyboardButton(f"🗳  {opt}  (0)", callback_data=f"poll_{poll_id}_{i}")])

    msg = await update.message.reply_text(
        f"🗳 {question}\nопрос от {label(d, update.effective_user.id)}\n\n"
        "Нажми на вариант, чтобы проголосовать:",
        reply_markup=InlineKeyboardMarkup(rows))

    d = load()
    for p in d["polls"]:
        if p["id"] == poll_id:
            p["msg_id"] = msg.message_id
            p["chat_id"] = msg.chat_id
    save(d)


async def cb_poll(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    _, poll_id, opt_idx = q.data.split("_")
    poll_id, opt_idx = int(poll_id), int(opt_idx)

    d = load()
    remember(d, q.from_user)
    if d["finalized"]:
        save(d)
        await q.answer("Меню закрыто!", show_alert=True)
        return

    poll_obj = next((p for p in d["polls"] if p["id"] == poll_id), None)
    if not poll_obj:
        save(d)
        return

    options = list(poll_obj["options"].keys())
    if opt_idx >= len(options):
        save(d)
        return

    uid = q.from_user.id
    for opt in options:
        poll_obj["options"][opt] = [u for u in poll_obj["options"][opt] if int(u) != uid]
    poll_obj["options"][options[opt_idx]].append(uid)
    save(d)

    rows, total = [], 0
    for i, opt in enumerate(options):
        users = poll_obj["options"][opt]
        total += len(users)
        mark = "✅ " if uid in [int(u) for u in users] else ""
        rows.append([InlineKeyboardButton(
            f"{mark}{opt}  ({len(users)})", callback_data=f"poll_{poll_id}_{i}")])

    await q.edit_message_text(
        f"🗳 {poll_obj['question']}\nопрос от {poll_obj['author']}  •  голосов: {total}\n\n"
        "Нажми на вариант, чтобы проголосовать:",
        reply_markup=InlineKeyboardMarkup(rows))


async def cmd_approve(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    pending = [x for x in d["dishes"] if not x["approved"]]
    save(d)

    if not pending:
        await update.message.reply_text("Все блюда утверждены или список пуст.\nМеню: /menu")
        return

    await update.message.reply_text(f"✅ Утверждение блюд ({len(pending)}):")
    for dish in pending:
        score = len(dish["up"]) - len(dish["down"])
        sign = "+" if score >= 0 else ""
        await update.message.reply_text(
            f"🔲 {dish['name']}\n👍 {len(dish['up'])}   👎 {len(dish['down'])}"
            f"   (рейтинг: {sign}{score})\nпредложил: {dish.get('author', '')}",
            reply_markup=approve_kb(dish))


async def cmd_menu(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["menu"]:
        await update.message.reply_text("Меню пустое.\n\nУтверди блюда: /approve")
        return
    header = "🏁 ФИНАЛЬНОЕ МЕНЮ 🥂" if d["finalized"] else "📋 Текущее меню"
    items = "\n".join(f"🎄  {i}" for i in d["menu"])
    hint = "" if d["finalized"] else "\n\nЗакрыть: /finalize"
    await update.message.reply_text(f"{header}\n\n{items}\n\nИтого: {len(d['menu'])} блюд{hint}")


async def cmd_finalize(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    if d["finalized"]:
        save(d)
        await update.message.reply_text("Меню уже закрыто! 🏁")
        return
    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Закрыть меню может только админ.")
        return
    if not d["menu"]:
        save(d)
        await update.message.reply_text("Сначала утверди хотя бы одно блюдо: /approve")
        return

    d["finalized"] = True
    save(d)
    items = "\n".join(f"🎄  {i}" for i in d["menu"])
    await update.message.reply_text(
        f"🏁 Меню закрыто! С Новым годом! 🥂🎆\n\n{items}\n\nВкусного вам стола!")


# ── разделы ───────────────────────────────────────────────────────────────────

def cat_text(d: dict, cat: dict) -> str:
    lines = [f"🍽 РАЗДЕЛ: {cat['name']}",
             "Отметь, что будешь есть/пить — остальное всё равно будет на столе.", ""]
    for it in cat["items"]:
        users = [int(u) for u in it["users"]]
        people = who_string(d, users) if users else "никто пока не выбрал"
        lines.append(f"{'🟢' if users else '⚪'} {it['name']} — {len(users)}: {people}")
    return "\n".join(lines)


async def cmd_cat(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Создавать разделы может только админ.")
        return

    parts = [p.strip() for p in " ".join(ctx.args).split("|") if p.strip()]
    if len(parts) < 2:
        save(d)
        await update.message.reply_text(
            "Формат: /cat Название | Вариант 1 | Вариант 2\n\n"
            "Примеры:\n/cat Мясо | Курица | Свинина\n"
            "/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью")
        return

    cat_name, items = parts[0], parts[1:]
    existing = next((c for c in d["cats"] if c["name"].lower() == cat_name.lower()), None)

    if existing:
        have = [i["name"].lower() for i in existing["items"]]
        for it in items:
            if it.lower() not in have:
                existing["items"].append({"name": it, "users": []})
        msg = f"➕ Варианты добавлены в «{cat_name}»"
    else:
        d["cats"].append({
            "id": next_id(d),
            "name": cat_name,
            "items": [{"name": it, "users": []} for it in items],
        })
        msg = f"✅ Раздел «{cat_name}» создан"

    save(d)
    await update.message.reply_text(msg + "\n\nОтметить свой выбор: /cats")


async def cmd_cats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["cats"]:
        await update.message.reply_text(
            "Разделов нет. Создай:\n/cat Мясо | Курица | Свинина\n"
            "/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью")
        return

    target = " ".join(ctx.args).strip().lower()
    cats = d["cats"]
    if target:
        cats = [c for c in cats if target in c["name"].lower()]
        if not cats:
            await update.message.reply_text("Раздел не найден. /cats — все")
            return

    for cat in cats:
        await update.message.reply_text(cat_text(d, cat), reply_markup=cat_kb(cat))


async def cmd_who(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["cats"]:
        await update.message.reply_text("Разделов нет. /cat Мясо | Курица | Свинина")
        return

    chunks = []
    for cat in d["cats"]:
        lines = [f"📌 {cat['name']}"]
        for it in cat["items"]:
            lines.append(f"  • {it['name']}: {who_string(d, [int(u) for u in it['users']])}")
        chunks.append("\n".join(lines))
    await update.message.reply_text("👥 КТО ЧТО ВЫБРАЛ\n\n" + "\n\n".join(chunks))


# ── деньги ────────────────────────────────────────────────────────────────────

def money_text(d: dict) -> str:
    m = d["money"]
    if not m["total"]:
        return ("💰 ДЕНЬГИ\n\nЕщё не посчитано.\n\n"
                "Задать: /money 5000 8 25.12\n"
                "(всего, человек, до какого числа)\n\n"
                "Калькулятор: /calc 5000/8")

    r = money_rates(m)
    paid = paid_shown(d)
    unpaid = unpaid_ids(d)
    if paid:
        line_paid = f"✅ Сдали ({len(paid)}): {who_string(d, paid)}"
    else:
        line_paid = "✅ Сдали: пока никто"
    if unpaid:
        line_unpaid = f"❌ Не сдали ({len(unpaid)}): {who_string(d, unpaid)}"
    else:
        line_unpaid = "❌ Не сдали: все сдали, красавцы!"

    if r["on"]:
        lines = ["💰 СКИДЫВАЕМСЯ — ЧЕСТНЫЙ ДЕЛЁЖ", "",
                 f"Всего нужно: {m['total']} ₽",
                 f"Человек: {m['people']}",
                 "",
                 f"🍖 Стол и бытовуха: {r['food']} ₽ — на всех {m['people']}",
                 f"🍷 Алкоголь: {r['booze']} ₽ ({r.get('pct', 50)}% бюджета) — "
                 f"только на пьющих {r['drinkers']}",
                 "",
                 f"👉 Пьющие ({r['drinkers']}): {r['per_drink']} ₽",
                 f"👉 Не пьют ({r['nondrinkers']}): {r['per_nodrink']} ₽",
                 f"   экономия {r['saved']} ₽"]
        add = r["per_drink"] - (m["per"] or 0)
        if add > 0:
            lines.append(f"   (пьющим +{add} ₽ к равной ставке {m['per']} ₽)")
        lines.append("")
    else:
        lines = ["💰 СКИДЫВАЕМСЯ", "",
                 f"Всего нужно: {m['total']} ₽",
                 f"Человек: {m['people']}",
                 f"С каждого: {m['per']} ₽", ""]

    nd_list = non_drink_ids(m)
    if nd_list:
        lines.append(f"🚫 Не пьют: {who_string(d, nd_list)}")
    else:
        lines.append("🚫 Не пьют: пока никто — /nondrink, чтобы отметить себя")
    lines.append("")

    liars = liar_shown(d)
    if liars:
        lines.append(f"🤥 Сказали, что скинули, а денег нет ({len(liars)}): "
                     f"{who_string(d, liars)}")
    lines += [line_paid, line_unpaid]

    dl = days_left(m["deadline"])
    if dl:
        lines += ["", dl]
    return "\n".join(lines)


async def cmd_money(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    nums = " ".join(ctx.args).replace("|", " ").split()

    if len(nums) >= 2:
        if not is_admin(update.effective_user.id):
            save(d)
            await update.message.reply_text("Сумму задаёт только админ.")
            return
        payload = {
            "total": nums[0],
            "people": nums[1],
            "deadline": nums[2] if len(nums) >= 3 else "",
            "booze_pct": nums[3].replace("%", "") if len(nums) >= 4 else 50,
            "chat_id": update.effective_chat.id,
        }
        ok, err = apply_action(d, update.effective_user.id, "money", payload)
        save(d)
        if not ok:
            await update.message.reply_text(err)
            return

        m = d["money"]
        r = money_rates(m)
        if r["on"]:
            extra = (r["per_drink"] * r["drinkers"]
                     + r["per_nodrink"] * r["nondrinkers"] - m["total"])
            head = (f"👉 Пьющие ({r['drinkers']}): {r['per_drink']} ₽\n"
                    f"👉 Не пьют ({r['nondrinkers']}): {r['per_nodrink']} ₽")
        else:
            extra = m["per"] * m["people"] - m["total"]
            head = f"👉 С каждого: {m['per']} ₽"
        tail = f"\nЗапас от округления: {extra} ₽" if extra > 0 else ""
        await update.message.reply_text(
            f"Считаем: {m['total']} ₽ на {m['people']} чел.\n{head}{tail}\n\n" + money_text(d),
            reply_markup=money_button_kb())
        return

    save(d)
    await update.message.reply_text(money_text(d), reply_markup=money_button_kb())


def find_member(d: dict, q: str):
    """Ищет участника по имени или @username."""
    q = (q or "").strip().lstrip("@").lower()
    if not q:
        return None
    for key, info in d["members"].items():
        uname = (info.get("username") or "").lstrip("@").lower()
        name = (info.get("name") or "").lower()
        if q in (uname, name):
            try:
                return int(key)
            except ValueError:
                continue
    return None


async def cmd_nondrink(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    arg = " ".join(ctx.args).strip()
    me = update.effective_user.id

    # раньше тут был переключатель режима — теперь он не нужен
    if arg.lower() in ("split", "делёж", "дележ", "режим"):
        save(d)
        await update.message.reply_text(
            "⚖️ Честный делёж включается сам — как только кого-то отметишь\n"
            "непьющим, ставки пересчитаются автоматически.\n\n"
            "/nondrink — отметить себя\n"
            "/nondrink @имя — отметить другого",
            reply_markup=money_button_kb())
        return

    # кого отмечаем: себя или указанного
    target = me
    if arg:
        found = find_member(d, arg)
        if not found:
            save(d)
            await update.message.reply_text(
                f"Не нашёл «{arg}» среди тех, кто заходил в бота.\n"
                "Пусть человек сам напишет /nondrink.")
            return
        target = found
        if target != me and not is_admin(me):
            save(d)
            await update.message.reply_text("Отмечать других может только админ.")
            return

    ok, err = apply_action(d, me, "nondrink", {"user_id": target})
    save(d)
    if not ok:
        await update.message.reply_text(err)
        return

    now_nd = target in non_drink_ids(d["money"])
    amount = amount_for(d["money"], target)
    who = "Ты" if target == me else label(d, target)
    if now_nd:
        text = f"🚫 {who} {'теперь не пьёшь' if target == me else 'теперь не пьёт'} — ставка {amount} ₽"
    else:
        text = f"🍷 {who} {'снова в пьющих' if target == me else 'снова в пьющих'} — ставка {amount} ₽"
    await update.message.reply_text(text + "\n\n" + money_text(d))


async def cmd_calc(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    raw = " ".join(ctx.args).replace(" ", "").replace(",", ".")

    if not raw:
        await update.message.reply_text(
            "Примеры:\n/calc 5000/8 — сколько с человека\n/calc 8*500 — общая сумма")
        return

    try:
        if "/" in raw:
            a, b = raw.split("/", 1)
            fa, fb = float(a), float(b)
            if fb == 0:
                raise ZeroDivisionError
            res = fa / fb
            text = f"{fa:g} / {fb:g} = {res:.2f}".rstrip("0").rstrip(".")
            text += f"\n\n👉 Округлить вверх: {-(-int(fa) // int(fb))} ₽ с человека"
        elif "*" in raw:
            a, b = raw.split("*", 1)
            text = f"{float(a):g} × {float(b):g} = {float(a) * float(b):g}"
        else:
            await update.message.reply_text("Нужен знак / или *. Пример: /calc 5000/8")
            return
    except (ValueError, ZeroDivisionError):
        await update.message.reply_text("Не смог посчитать. Пример: /calc 5000/8")
        return

    await update.message.reply_text(text)


async def cmd_remind(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    m = d["money"]

    if not m["total"]:
        save(d)
        await update.message.reply_text("Сначала задай сумму: /money 5000 8 25.12")
        return

    unpaid = unpaid_ids(d)
    liars = liar_shown(d)
    save(d)
    if not unpaid and not liars:
        await update.message.reply_text("Все сдали! 🎉")
        return

    r = money_rates(m)
    where = (f"Скинуться: пьющие {r['per_drink']} ₽, не пьющие {r['per_nodrink']} ₽."
             if r["on"] else f"Скинуться по {m['per']} ₽.")
    body = "\n".join(f"  • {label(d, u)} — {amount_for(m, u)} ₽" for u in unpaid)
    tail = ""
    if liars:
        tail = ("\n\n🤥 Сказали, что скинули, а денег нет: " + who_string(d, liars))
    await update.message.reply_text(
        f"🔔 НАПОМИНАНИЕ\n\n{where}\n{days_left(m['deadline'])}\n\n"
        f"Ещё не сдали ({len(unpaid)}):\n{body}{tail}\n\nОтметить оплату: /money")


async def cmd_auto(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    arg = " ".join(ctx.args).strip().lower()

    if arg in ("off", "выкл", "стоп", "нет"):
        d["money"]["remind_time"] = ""
        save(d)
        await update.message.reply_text("🔕 Автонапоминание выключено.")
        return

    if not arg:
        cur = d["money"].get("remind_time")
        save(d)
        status = f"каждый день в {cur}" if cur else "выключено"
        await update.message.reply_text(
            f"Автонапоминание: {status}\n\nВключить: /auto 20:00\nВыключить: /auto off")
        return

    try:
        hh, mm = arg.replace(".", ":").split(":")
        hh, mm = int(hh), int(mm)
        assert 0 <= hh < 24 and 0 <= mm < 60
    except (ValueError, AssertionError):
        save(d)
        await update.message.reply_text("Формат: /auto 20:00")
        return

    d["money"]["remind_time"] = f"{hh:02d}:{mm:02d}"
    d["money"]["chat_id"] = update.effective_chat.id
    save(d)
    schedule_reminder(ctx.application, update.effective_chat.id, hh, mm)
    await update.message.reply_text(
        f"⏰ Готово! Каждый день в {hh:02d}:{mm:02d} напомню, кто не сдал.\nВыключить: /auto off")


async def daily_reminder(context: ContextTypes.DEFAULT_TYPE):
    d = load()
    m = d["money"]
    chat_id = m.get("chat_id")
    if not chat_id or not m["total"]:
        return
    unpaid = unpaid_ids(d)
    liars = liar_shown(d)
    if not unpaid and not liars:
        return
    tail = f"\n🤥 Сказали, что скинули: {who_string(d, liars)}" if liars else ""
    try:
        await context.bot.send_message(
            chat_id,
            f"🔔 Напоминание: скинуться по {m['per']} ₽\n{days_left(m['deadline'])}\n\n"
            f"Не сдали ({len(unpaid)}): {who_string(d, unpaid)}{tail}\n\nОтметить: /money")
    except Exception as e:
        logger.warning("Напоминание не ушло: %s", e)


def schedule_reminder(app, chat_id: int, hh: int, mm: int) -> None:
    jq = getattr(app, "job_queue", None)
    if not jq:
        logger.warning("JobQueue нет — автонапоминание не включится")
        return
    for job in jq.get_jobs_by_name("daily_remind"):
        job.schedule_removal()
    jq.run_daily(daily_reminder, time=dtime(hour=hh, minute=mm), name="daily_remind")


# ── чеклист ───────────────────────────────────────────────────────────────────

async def cmd_buy(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text(
            "Список меняет только админ.\nОтмечать купленное можно в /shop.")
        return

    ok, err = apply_action(d, update.effective_user.id, "shop_add", {"name": " ".join(ctx.args)})
    save(d)
    if not ok:
        await update.message.reply_text(err + "\n\nПример: /buy Мангал, Уголь, Мясо")
        return
    await update.message.reply_text("🛒 Добавлено. Смотреть: /shop")


def shop_line(s: dict, d: dict) -> str:
    line = s["name"]
    if s.get("qty"):
        line += f" — {s['qty']}"
    if s.get("taken"):
        who = label(d, s["by"]) if s.get("by") else ""
        return f"  ✅ {line}" + (f" ({who})" if who else "")
    return f"  ⬜ {line}"


def shop_text(d: dict) -> str:
    if not d["shop"]:
        return ("🛒 Список пуст.\n\n"
                "Утверди блюда (/approve) — продукты добавятся сами,\n"
                "или добавь вручную: /buy Мангал, Уголь")

    done = [x for x in d["shop"] if x["taken"]]
    left = [x for x in d["shop"] if not x["taken"]]
    lines = [f"🛒 ЗАКУПКИ  ({len(done)}/{len(d['shop'])} готово)", ""]
    if left:
        lines.append("КУПИТЬ:")
        lines += [shop_line(x, d) for x in left]
    if done:
        lines += ["", "УЖЕ ВЗЯЛИ:"] + [shop_line(x, d) for x in done]

    unmatched = d.get("config", {}).get("unmatched") or []
    if unmatched:
        lines += ["", "⚠️ Не знаю рецепт: " + ", ".join(unmatched),
                  "Задай вручную: /recipe Блюдо | Продукт | Продукт"]
    return "\n".join(lines)


async def cmd_shop(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    if not d["shop"]:
        save(d)
        await update.message.reply_text(shop_text(d))
        return
    save(d)
    await update.message.reply_text(shop_text(d), reply_markup=shop_kb(d))


async def cmd_recalc(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Пересчитывать может только админ.")
        return

    report = recalc_shop(d)
    save(d)

    lines = ["🔄 Пересчёт списка закупок", ""]
    if report["matched"]:
        lines.append("Учтено блюд:")
        lines += [f"  • {x}" for x in report["matched"]]
    if report["unmatched"]:
        lines += ["", "Без рецепта (добавь вручную через /recipe):"]
        lines += [f"  • {x}" for x in report["unmatched"]]
    if not report["matched"] and not report["unmatched"]:
        lines.append("Нет утверждённых блюд — нечего считать.")

    lines += ["", shop_text(d)]
    await update.message.reply_text("\n".join(lines),
                                    reply_markup=shop_kb(d) if d["shop"] else None)


async def cmd_recipe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    raw = " ".join(ctx.args).strip()

    if not raw:
        save(d)
        custom = sorted((d.get("recipes") or {}).keys())
        text = (
            "📖 РЕЦЕПТЫ\n\n"
            "Бот сам знает 25 блюд: оливье, шуба, винегрет, мясо по-французски, "
            "шашлык, курица, утка, пюре, плов, грибы, холодец, шарлотка, блины, "
            "бутерброды с икрой, нарезки, мандарины и др.\n\n"
            "Свой рецепт — просто список продуктов:\n"
            "/recipe Панкейки | Мука | Молоко | Яйца\n\n"
        )
        if custom:
            text += "Твои рецепты: " + ", ".join(custom)
        else:
            text += "Своих рецептов пока нет."
        await update.message.reply_text(text)
        return

    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Рецепты задаёт только админ.")
        return

    parts = raw.split("|", 1)
    if len(parts) < 2:
        save(d)
        await update.message.reply_text(
            "Формат: /recipe Блюдо | Продукт | Продукт\n\n"
            "Пример: /recipe Панкейки | Мука | Молоко | Яйца")
        return

    dish_name = parts[0].strip()
    ok, err = apply_action(d, update.effective_user.id, "recipe_set",
                           {"dish": dish_name, "items": parts[1]})
    save(d)
    if not ok:
        await update.message.reply_text(err)
        return

    items = parse_custom_recipe(parts[1])
    body = "\n".join(f"  • {i}" for i in items)
    await update.message.reply_text(
        f"✅ Рецепт «{dish_name}» сохранён:\n{body}\n\n"
        "Продукты добавлены в закупки. Список: /shop")


async def cmd_restore(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Только админ может вернуть позиции.")
        return

    hidden = d.setdefault("config", {}).get("shop_hidden") or []
    if not hidden:
        save(d)
        await update.message.reply_text("Скрытых позиций нет — всё на месте. /shop")
        return

    names = ", ".join(hidden)
    d["config"]["shop_hidden"] = []
    recalc_shop(d)
    save(d)
    await update.message.reply_text(
        f"↩️ Вернул в список: {names}\n\n" + shop_text(d),
        reply_markup=shop_kb(d) if d["shop"] else None)


async def cmd_shopclear(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)
    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Чистить список может только админ.")
        return
    before = len(d["shop"])
    d["shop"] = [s for s in d["shop"] if not s["taken"]]
    save(d)
    await update.message.reply_text(
        f"🧹 Убрано: {before - len(d['shop'])}. Осталось: {len(d['shop'])}")


# ── роли ──────────────────────────────────────────────────────────────────────

def role_users(r: dict) -> list:
    return [int(u) for u in r.get("users", [])]


def roles_text(d: dict) -> str:
    lines = ["🧹 ОБЯЗАННОСТИ", ""]
    for r in d["roles"]:
        users = role_users(r)
        if users:
            people = ", ".join(label(d, u) for u in users)
            lines.append(f"🔒 {r['name']} — {len(users)}: {people}")
        else:
            lines.append(f"🔓 {r['name']} — свободно")
    if d["roles"] and all(role_users(r) for r in d["roles"]):
        lines += ["", "Все роли разобраны 🎉"]
    lines += ["", "В одну роль могут записаться несколько человек."]
    return "\n".join(lines)


async def cmd_roles(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    remember(d, update.effective_user)

    parts = [p.strip() for p in " ".join(ctx.args).split("|") if p.strip()]
    if parts:
        if not is_admin(update.effective_user.id):
            save(d)
            await update.message.reply_text("Создавать роли может только админ.")
            return
        added = []
        for name in parts:
            if any(r["name"].lower() == name.lower() for r in d["roles"]):
                continue
            d["roles"].append({"id": next_id(d), "name": name, "users": []})
            added.append(name)
        save(d)
        if added:
            await update.message.reply_text(
                "🧹 Роли созданы: " + ", ".join(added) + "\n\nРазобрать: /roles")
        else:
            await update.message.reply_text("Такие роли уже есть. /roles")
        return

    save(d)
    if not d["roles"]:
        await update.message.reply_text(
            "Ролей нет. Создать:\n/roles Уборка у Казаха | Закупка еды | Готовка | Мангал")
        return

    await update.message.reply_text(roles_text(d), reply_markup=role_kb(d))


# ── колбэки ───────────────────────────────────────────────────────────────────

async def cb_vote(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    action, dish_id = q.data.split("_", 1)
    d = load()
    remember(d, q.from_user)

    ok, err = apply_action(d, q.from_user.id, "vote",
                           {"dish_id": int(dish_id), "dir": action})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    dish = next((x for x in d["dishes"] if x["id"] == int(dish_id)), None)
    if dish:
        await q.edit_message_text(dish_text(dish), reply_markup=vote_kb(dish))


async def cb_approve(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    action, dish_id = q.data.split("_", 1)

    d = load()
    remember(d, q.from_user)
    ok, err = apply_action(d, q.from_user.id, "approve",
                           {"dish_id": int(dish_id), "approve": action == "appr"})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    await q.answer("Готово")
    dish = next((x for x in d["dishes"] if x["id"] == int(dish_id)), None)
    if dish:
        if action == "appr":
            text = f"✅ {dish['name']} — в меню!  👍 {len(dish['up'])}"
        else:
            text = f"❌ {dish['name']} — отклонено."
        try:
            await q.edit_message_text(text)
        except Exception:
            pass


async def cb_pref(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    _, cat_id, idx = q.data.split(":")
    d = load()
    remember(d, q.from_user)
    ok, err = apply_action(d, q.from_user.id, "pref",
                           {"cat_id": int(cat_id), "idx": int(idx)})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    cat = next((c for c in d["cats"] if c["id"] == int(cat_id)), None)
    if cat:
        await q.edit_message_text(cat_text(d, cat), reply_markup=cat_kb(cat))


async def cb_shop(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    item_id = int(q.data.split(":")[1])

    d = load()
    remember(d, q.from_user)
    ok, err = apply_action(d, q.from_user.id, "shop_toggle", {"id": item_id})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    await q.answer("Отмечено")
    await q.edit_message_text(shop_text(d), reply_markup=shop_kb(d))


async def cb_role_take(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    role_id = int(q.data.split(":")[1])

    d = load()
    remember(d, q.from_user)
    role = next((r for r in d["roles"] if r["id"] == role_id), None)
    if not role:
        save(d)
        await q.answer("Роль не найдена", show_alert=True)
        return

    uid = q.from_user.id
    users = role_users(role)
    if uid in users:
        await q.answer("Ты уже в этой роли")
        return

    ok, err = apply_action(d, uid, "role", {"id": role_id})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    await q.answer(f"Записал на «{role['name']}» 👍")
    await q.edit_message_text(roles_text(d), reply_markup=role_kb(d))


async def cb_role_leave(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    role_id = int(q.data.split(":")[1])

    d = load()
    remember(d, q.from_user)
    role = next((r for r in d["roles"] if r["id"] == role_id), None)
    if not role:
        save(d)
        await q.answer("Роль не найдена", show_alert=True)
        return

    uid = q.from_user.id
    if uid not in role_users(role):
        await q.answer("Ты не записан на эту роль")
        return

    ok, err = apply_action(d, uid, "role", {"id": role_id})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    await q.answer("Вышел из роли")
    await q.edit_message_text(roles_text(d), reply_markup=role_kb(d))


async def cb_paid(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    d = load()
    remember(d, q.from_user)
    ok, err = apply_action(d, q.from_user.id, "paid", {})
    save(d)
    if not ok:
        await q.answer(err, show_alert=True)
        return

    await q.answer("Отмечено" if q.from_user.id in paid_ids(d) else "Отметка снята")
    await q.edit_message_text(money_text(d), reply_markup=money_button_kb())


# ── список участников ─────────────────────────────────────────────────────────

async def cmd_kick(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Убрать человека из списка участников (только админ)."""
    d = load()
    me = update.effective_user.id
    remember(d, update.effective_user, join=True)

    if not is_admin(me):
        save(d)
        await update.message.reply_text("Убирать из списка может только админ.")
        return

    arg = " ".join(ctx.args).strip()
    reply = getattr(update.message, "reply_to_message", None)
    target = None
    if reply is not None and getattr(reply, "from_user", None):
        target = reply.from_user.id            # ответом на сообщение — самый надёжный способ
    elif arg:
        target = _int_or_none(arg) or find_member(d, arg)

    if target is None:
        save(d)
        await update.message.reply_text(
            "Кого удалить совсем?\n\n"
            "/kick @имя — по нику\n"
            "/kick 123456789 — по ID\n"
            "Или ответь на сообщение человека и напиши /kick\n\n"
            "🗑 Удаляет безвозвратно. Если нужно просто убрать из списка — /hide\n"
            "Кто просто заходил: /ghosts")
        return

    if int(target) == int(me):
        save(d)
        await update.message.reply_text("Себя из списка убрать нельзя.")
        return

    was = label(d, target)
    if not forget_member(d, target):
        save(d)
        await update.message.reply_text(f"«{was}» и так не было в списке.")
        return

    save(d)
    left = len(members_list(d, non_drink_ids(d["money"])))
    await update.message.reply_text(
        f"🗑 «{was}» удалён совсем.\n"
        f"Вместе с ним сняты отметки об оплате, «не пьёт», выбор в разделах и роли.\n"
        f"Вернуть его уже не получится.\n\n"
        f"В списке осталось: {left}")


def _resolve_target(d: dict, update, ctx):
    """
    Кого имеет в виду админ: ответ на сообщение, ID или @ник.

    Ответ на сообщение — самый надёжный способ: там user_id настоящий,
    даже если человек ни разу не открывал панель.
    """
    reply = getattr(update.message, "reply_to_message", None)
    if reply is not None and getattr(reply, "from_user", None):
        return reply.from_user.id

    arg = " ".join(ctx.args).strip()
    if not arg:
        return None
    return _int_or_none(arg) or find_member(d, arg)


async def cmd_hide(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Скрыть человека из общих списков (только админ). Данные остаются."""
    d = load()
    me = update.effective_user.id
    remember(d, update.effective_user, join=True)

    if not is_admin(me):
        save(d)
        await update.message.reply_text("Скрывать из списка может только админ.")
        return

    target = _resolve_target(d, update, ctx)
    if target is None:
        save(d)
        await update.message.reply_text(
            "Кого скрыть?\n\n"
            "/hide @имя — по нику\n"
            "/hide 123456789 — по ID\n"
            "Или ответь на сообщение человека и напиши /hide\n\n"
            "Скрытые видны только тебе: /hidden")
        return

    if int(target) == int(me):
        save(d)
        await update.message.reply_text("Себя скрыть нельзя.")
        return

    was = label(d, target)
    if str(target) not in d["members"]:
        save(d)
        await update.message.reply_text(f"«{was}» и так нет в списке.")
        return

    if not hide_member(d, target):
        save(d)
        await update.message.reply_text(f"«{was}» уже скрыт. Посмотреть: /hidden")
        return

    save(d)
    visible = len(members_list(d, non_drink_ids(d["money"])))
    await update.message.reply_text(
        f"🙈 «{was}» скрыт из общих списков.\n"
        f"Данные на месте: оплата, «не пьёт», роли и голоса сохранены.\n\n"
        f"В общем списке: {visible}\n"
        f"Вернуть: /hidden")


async def cmd_hidden(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Список скрытых — видит только админ."""
    d = load()
    me = update.effective_user.id
    remember(d, update.effective_user, join=True)
    save(d)

    if not is_admin(me):
        await update.message.reply_text("Список скрытых видит только админ.")
        return

    hid = sorted(hidden_ids(d))
    if not hid:
        await update.message.reply_text(
            "🙈 Скрытых нет.\n\n"
            "Скрыть человека: /hide @имя или крестик в панели.")
        return

    paid = paid_ids(d)
    lines = []
    for u in hid[:40]:
        marks = []
        if u in paid:
            marks.append("✅ сдал")
        if u in non_drink_ids(d["money"]):
            marks.append("не пьёт")
        lines.append(f"· {label(d, u)}" + (f" — {', '.join(marks)}" if marks else ""))

    text = (f"🙈 Скрытые из общего списка ({len(hid)}):\n" +
            "\n".join(lines) +
            ("\nи ещё " + str(len(hid) - 40) if len(hid) > 40 else "") +
            "\n\nДанные у них целы. Нажми, чтобы вернуть:")

    rows = [[InlineKeyboardButton(f"↩️ Вернуть: {label(d, u)}",
                                  callback_data=f"unhide_{u}")] for u in hid[:25]]
    if len(hid) > 25:
        text += "\n\n(кнопки для первых 25 — остальных верни через /unhide ID)"
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(rows))


async def cb_unhide(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    d = load()
    if not is_admin(q.from_user.id):
        await q.answer("Только админ", show_alert=True)
        return

    target = _int_or_none(q.data.split("_", 1)[1])
    was = label(d, target)
    if not unhide_member(d, target):
        await q.answer("Он уже не скрыт", show_alert=True)
        return
    save(d)
    await q.answer(f"{was} снова в списке")
    await q.edit_message_text(
        f"↩️ «{was}» вернулся в общий список.\n\n"
        f"В списке: {len(members_list(d, non_drink_ids(d['money'])))}")


async def cmd_unhide(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Вернуть скрытого человека в общий список."""
    d = load()
    me = update.effective_user.id
    remember(d, update.effective_user, join=True)
    save(d)

    if not is_admin(me):
        await update.message.reply_text("Возвращать в список может только админ.")
        return

    target = _resolve_target(d, update, ctx)
    if target is None:
        save(d)
        await update.message.reply_text(
            "Кого вернуть? /unhide @имя, /unhide ID или ответом на сообщение.\n"
            "Список скрытых: /hidden")
        return

    was = label(d, target)
    if not unhide_member(d, target):
        await update.message.reply_text(f"«{was}» не скрыт.")
        return
    save(d)
    await update.message.reply_text(
        f"↩️ «{was}» вернулся в общий список.\n\n"
        f"В списке: {len(members_list(d, non_drink_ids(d['money'])))}")


async def _mark_paid(update: Update, ctx, state: str):
    """
    Отметка оплаты админом: сдал / не сдал / сказал-что-сдал-а-нет.

    Одна логика на три команды, чтобы тексты не разъезжались.
    """
    d = load()
    me = update.effective_user.id
    remember(d, update.effective_user, join=True)

    if not is_admin(me):
        save(d)
        await update.message.reply_text("Отмечать оплату может только админ.")
        return

    if not d["money"]["total"]:
        save(d)
        await update.message.reply_text("Сначала задай сумму: /money 5000 8 25.12")
        return

    target = _resolve_target(d, update, ctx)
    if target is None:
        save(d)
        ask = {"paid": "Кого отметить сдавшим?",
               "no": "С кого снять отметку об оплате?",
               "liar": "Кого записать в пиздоболы?"}.get(state, "Кого отметить?")
        how = {"paid": "/paid @имя или /paid 123456789\n"
                        "Или ответь на сообщение человека и напиши /paid",
               "no": "/unpaid @имя или /unpaid 123456789\n"
                     "Или ответь на сообщение человека и напиши /unpaid",
               "liar": "/liar @имя или /liar 123456789\n"
                       "Или ответь на сообщение человека и напиши /liar"}.get(state, "")
        await update.message.reply_text(
            f"{ask}\n\n{how}\n\nКто есть в списке: /money")
        return

    ok, err = apply_action(d, me, "paid_set", {"user_id": target, "state": state})
    save(d)
    if not ok:
        await update.message.reply_text(err)
        return

    who = label(d, target)
    amount = amount_for(d["money"], target)
    if state == "paid":
        text = f"✅ «{who}» — в списке сдавших ({amount} ₽)."
    elif state == "liar":
        text = (f"🤥 «{who}» — в пиздоболах.\n"
                f"Сказал, что скинул {amount} ₽, а денег нет.\n"
                f"Когда скинет: /paid {who}")
    else:
        text = f"↩️ «{who}» — снова в должниках ({amount} ₽)."

    await update.message.reply_text(f"{text}\n\nЕщё не сдали: {len(unpaid_ids(d))}")


async def cmd_paid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Отметить, что человек скинул (только админ)."""
    await _mark_paid(update, ctx, "paid")


async def cmd_unpaid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Снять отметку об оплате (только админ)."""
    await _mark_paid(update, ctx, "no")


async def cmd_liar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Отметить «сказал, что скинул, а денег нет» (только админ)."""
    await _mark_paid(update, ctx, "liar")


async def cmd_ghosts(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Показать тех, кто только запускал бота и ничего не выбирал."""
    d = load()
    me = update.effective_user.id
    remember(d, update.effective_user, join=True)
    save(d)

    if not is_admin(me):
        await update.message.reply_text("Список гостей видит только админ.")
        return

    ghosts = ghost_ids(d)
    if not ghosts:
        await update.message.reply_text(
            "👻 Гостей нет — в списке только те, кто реально участвует.")
        return

    names = ", ".join(label(d, u) for u in ghosts[:40])
    if len(ghosts) > 40:
        names += f" и ещё {len(ghosts) - 40}"
    await update.message.reply_text(
        f"👻 Просто заходили ({len(ghosts)}):\n{names}\n\n"
        "В списках они не мешают: не висят в «не сдали» и не считаются "
        "участниками. Можно убрать совсем.",
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("🗑 Убрать всех", callback_data="ghost_clear")]]))


async def cb_ghost_clear(update: Update, _ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    d = load()
    if not is_admin(q.from_user.id):
        await q.answer("Только админ", show_alert=True)
        return

    ghosts = ghost_ids(d)
    for u in ghosts:
        forget_member(d, u)
    save(d)

    left = len(members_list(d, non_drink_ids(d["money"])))
    await q.answer(f"Убрано: {len(ghosts)}")
    await q.edit_message_text(
        f"🗑 Убрал {len(ghosts)} гостей.\nВ списке осталось: {left}")


# ── сброс ─────────────────────────────────────────────────────────────────────

async def cmd_reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    d = load()
    if not is_admin(update.effective_user.id):
        save(d)
        await update.message.reply_text("Сбросить всё может только админ.")
        return
    if " ".join(ctx.args).strip().lower() not in ("да", "yes", "подтверждаю"):
        save(d)
        await update.message.reply_text(
            "⚠️ Удалит ВСЁ: блюда, разделы, деньги, чеклист, роли.\n\n"
            "Если точно уверен: /reset да")
        return
    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    jq = getattr(ctx.application, "job_queue", None)
    if jq:
        for job in jq.get_jobs_by_name("daily_remind"):
            job.schedule_removal()
    await update.message.reply_text("🗑 Всё сброшено.\n\n/start")


# ══════════════════════════════════════════════════════════════════════════════
#  ЗАПУСК
# ══════════════════════════════════════════════════════════════════════════════

async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error("Ошибка при обработке:", exc_info=context.error)


async def post_init(app: Application):
    try:
        d = load()
        m = d["money"]
        if m.get("remind_time") and m.get("chat_id"):
            try:
                hh, mm = m["remind_time"].split(":")
                schedule_reminder(app, m["chat_id"], int(hh), int(mm))
                print(f"⏰ Автонапоминание: {m['remind_time']}")
            except Exception as e:
                print(f"⚠️  Напоминание не восстановлено: {e}")

        url = public_url()
        print(f"🔗 Адрес панели: {url or 'НЕ ОПРЕДЕЛЁН'}")
        if url:
            await install_menu_button(app.bot, url)
        else:
            print("⚠️  Адрес неизвестен — отправь в чат: /seturl https://твой-домен.up.railway.app")
    except Exception as e:
        print(f"❌ post_init упал: {e}")


def register_handlers(app: Application) -> None:
    cmds = [
        ("start", cmd_start),
        ("help", cmd_help),
        ("app", cmd_app),
        ("seturl", cmd_seturl),
        ("suggest", cmd_suggest),
        ("list", cmd_list),
        ("poll", cmd_poll),
        ("approve", cmd_approve),
        ("menu", cmd_menu),
        ("finalize", cmd_finalize),
        ("cat", cmd_cat),
        ("cats", cmd_cats),
        ("who", cmd_who),
        ("money", cmd_money),
        ("nondrink", cmd_nondrink),
        ("calc", cmd_calc),
        ("remind", cmd_remind),
        ("auto", cmd_auto),
        ("buy", cmd_buy),
        ("shop", cmd_shop),
        ("shopclear", cmd_shopclear),
        ("recalc", cmd_recalc),
        ("recipe", cmd_recipe),
        ("restore", cmd_restore),
        ("roles", cmd_roles),
        ("paid", cmd_paid),
        ("unpaid", cmd_unpaid),
        ("liar", cmd_liar),
        ("hide", cmd_hide),
        ("unhide", cmd_unhide),
        ("hidden", cmd_hidden),
        ("kick", cmd_kick),
        ("ghosts", cmd_ghosts),
        ("reset", cmd_reset),
    ]
    for name, fn in cmds:
        app.add_handler(CommandHandler(name, fn))

    app.add_handler(CallbackQueryHandler(cb_vote, pattern=r"^(up|dn)_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_poll, pattern=r"^poll_\d+_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_approve, pattern=r"^(appr|rjct)_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_pref, pattern=r"^pref:\d+:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_shop, pattern=r"^shop:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_role_take, pattern=r"^role_take:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_role_leave, pattern=r"^role_leave:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_paid, pattern=r"^paid_toggle$"))
    app.add_handler(CallbackQueryHandler(cb_ghost_clear, pattern=r"^ghost_clear$"))
    app.add_handler(CallbackQueryHandler(cb_unhide, pattern=r"^unhide_\d+$"))
    app.add_error_handler(on_error)


async def main() -> None:
    if not TOKEN:
        print("❌ Нет BOT_TOKEN")
        return

    print(f"📁 Данные: {DATA_FILE}")
    print(f"👤 Админы: {sorted(ADMIN_IDS)}")

    app = Application.builder().token(TOKEN).post_init(post_init).build()
    register_handlers(app)

    await app.initialize()
    await app.start()
    if app.updater:
        await app.updater.start_polling(drop_pending_updates=True)

    runner = web.AppRunner(build_web_app())
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"🌐 Веб-сервер слушает порт {PORT}")
    print("🤖  Бот и панель запущены!")

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        if app.updater:
            await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
