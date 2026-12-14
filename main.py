#!/usr/bin/env python3
"""
🎄 Новогодний Колпак — Telegram бот для согласования стола
Разделы • алкоголь • деньги • напоминания • чеклист • роли
"""

import json
import os
import logging
from datetime import datetime, time as dtime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "")
DATA_DIR = os.environ.get("DATA_DIR", ".")
DATA_FILE = os.path.join(DATA_DIR, "menu_data.json")


# ══════════════════════════════════════════════════════════════════════════════
#  ХРАНИЛИЩЕ
# ══════════════════════════════════════════════════════════════════════════════

def default_state() -> dict:
    return {
        "_id": 1,
        "finalized": False,
        "dishes": [],      # блюда-предложения
        "polls": [],       # опросы один-из-многих
        "menu": [],        # утверждённые блюда
        "cats": [],        # разделы: {"id","name","items":[{"name","users":[]}]}
        "shop": [],        # чеклист: {"id","name","taken","by"}
        "roles": [],       # роли: {"id","name","uid","uname"}
        "members": {},     # известные участники: {"uid": {"name","username"}}
        "money": {
            "total": 0,
            "people": 0,
            "per": 0,
            "deadline": "",
            "paid": [],
            "chat_id": None,
            "remind_time": "",
        },
    }


def load() -> dict:
    base = default_state()
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
        for k, v in base.items():
            if k not in data:
                data[k] = v
        for k, v in base["money"].items():
            if k not in data["money"]:
                data["money"][k] = v
        return data
    return base


def save(d: dict) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def next_id(d: dict) -> int:
    nid = d["_id"]
    d["_id"] += 1
    return nid


# ══════════════════════════════════════════════════════════════════════════════
#  УТИЛИТЫ
# ══════════════════════════════════════════════════════════════════════════════

def remember(d: dict, user) -> None:
    """Запоминаем всех, кто пользовался ботом — для списков должников."""
    uname = f"@{user.username}" if user.username else ""
    d["members"][str(user.id)] = {"name": user.first_name or "Гость", "username": uname}


def label(d: dict, uid) -> str:
    m = d["members"].get(str(uid))
    if not m:
        return "кто-то"
    return m["username"] or m["name"]


def who_string(d: dict, uids: list) -> str:
    if not uids:
        return "—"
    return ", ".join(label(d, u) for u in uids)


def parse_deadline(s: str):
    s = s.strip()
    for fmt, need_year in (("%d.%m.%Y", False), ("%d.%m.%y", False), ("%d.%m", True), ("%d/%m", True)):
        try:
            dt = datetime.strptime(s, fmt)
            if need_year:
                dt = dt.replace(year=datetime.now().year)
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


# ══════════════════════════════════════════════════════════════════════════════
#  /start  /help
# ══════════════════════════════════════════════════════════════════════════════

HELP = """🎄 ЧТО УМЕЕТ БОТ

🍽 БЛЮДА
/suggest Оливье — предложить блюдо
/list — все блюда с кнопками 👍/👎
/approve — утвердить блюда в меню
/menu — текущее меню
/finalize — закрыть меню
/poll Картошка | Пюре | Отварная — опрос

🍖 РАЗДЕЛЫ «КТО ЧТО БУДЕТ»
/cat Мясо | Курица | Свинина — создать раздел
/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью
/cats — все разделы с кнопками выбора
/who — кто что выбрал, текстом

💰 ДЕНЬГИ
/money 5000 8 25.12 — всего, человек, до какого числа
/money — статус: кто сдал, кто нет
/calc 5000/8 — калькулятор (можно 8*500)
/remind — напомнить должникам
/auto 20:00 — ежедневное автонапоминание
/auto off — выключить автонапоминание

🛒 ЧЕКЛИСТ ПОКУПОК
/buy Мангал — добавить пункт
/buy Мангал, Уголь, Мясо — несколько сразу
/shop — список с галочками
/shopclear — убрать отмеченное

🧹 РОЛИ И ОБЯЗАННОСТИ
/roles Уборка у Казаха | Закупка еды | Готовка | Мангал — создать
/roles — список с кнопкой «Взять»

🗑 /reset — сбросить ВСЁ"""


async def cmd_start(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    save(d)
    await update.message.reply_text(
        "🎄 Привет! Я помогу согласовать новогодний стол.\n\n" + HELP
    )


async def cmd_help(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP)


# ══════════════════════════════════════════════════════════════════════════════
#  БЛЮДА
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_suggest(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    if d["finalized"]:
        save(d)
        await update.message.reply_text("🏁 Меню уже финализировано, новые предложения не принимаются.")
        return

    name = " ".join(ctx.args).strip()
    if not name:
        save(d)
        await update.message.reply_text("Укажи название блюда:\n/suggest Салат Оливье")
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
    await update.message.reply_text(
        f"✅ Добавлено: {name}\nПосмотреть всё и проголосовать: /list"
    )


def dish_text(dish: dict) -> str:
    status = "✅" if dish["approved"] else "🔲"
    return (
        f"{status} {dish['name']}\n"
        f"👍 {len(dish['up'])}   👎 {len(dish['down'])}\n"
        f"предложил: {dish['author']}"
    )


def vote_kb(dish: dict) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(f"👍  {len(dish['up'])}", callback_data=f"up_{dish['id']}"),
        InlineKeyboardButton(f"👎  {len(dish['down'])}", callback_data=f"dn_{dish['id']}"),
    ]])


async def cmd_list(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["dishes"]:
        await update.message.reply_text("Пока нет предложений.\n\nДобавь первым: /suggest Оливье")
        return

    await update.message.reply_text(f"📋 Предложения ({len(d['dishes'])}):")
    for dish in d["dishes"]:
        await update.message.reply_text(
            dish_text(dish), reply_markup=None if d["finalized"] else vote_kb(dish)
        )


async def cb_vote(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    action, dish_id = q.data.split("_", 1)
    dish_id = int(dish_id)

    d = load()
    remember(d, q.from_user)
    if d["finalized"]:
        save(d)
        await q.answer("Меню уже финализировано!", show_alert=True)
        return

    dish = next((x for x in d["dishes"] if x["id"] == dish_id), None)
    if not dish:
        save(d)
        return

    uid = q.from_user.id
    if action == "up":
        if uid in dish["up"]:
            dish["up"].remove(uid)
        else:
            dish["up"].append(uid)
            if uid in dish["down"]:
                dish["down"].remove(uid)
    else:
        if uid in dish["down"]:
            dish["down"].remove(uid)
        else:
            dish["down"].append(uid)
            if uid in dish["up"]:
                dish["up"].remove(uid)

    save(d)
    await q.edit_message_text(dish_text(dish), reply_markup=vote_kb(dish))


async def cmd_poll(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    if d["finalized"]:
        save(d)
        await update.message.reply_text("🏁 Меню финализировано.")
        return

    parts = [p.strip() for p in " ".join(ctx.args).split("|") if p.strip()]
    if len(parts) < 3:
        save(d)
        await update.message.reply_text(
            "Формат: /poll Вопрос | Вариант 1 | Вариант 2\n\n"
            "Пример:\n/poll Картошка | Пюре | Отварная | Запечённая"
        )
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

    kb = [[InlineKeyboardButton(f"🗳  {opt}  (0)", callback_data=f"poll_{poll_id}_{i}")]
          for i, opt in enumerate(options)]
    msg = await update.message.reply_text(
        f"🗳 {question}\nопрос от {label(d, update.effective_user.id)}\n\n"
        "Нажми на вариант, чтобы проголосовать:",
        reply_markup=InlineKeyboardMarkup(kb),
    )
    d = load()
    for p in d["polls"]:
        if p["id"] == poll_id:
            p["msg_id"] = msg.message_id
            p["chat_id"] = msg.chat_id
    save(d)


async def cb_poll(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    _, poll_id, opt_idx = q.data.split("_")
    poll_id, opt_idx = int(poll_id), int(opt_idx)

    d = load()
    remember(d, q.from_user)
    if d["finalized"]:
        save(d)
        await q.answer("Меню финализировано!", show_alert=True)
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
        if uid in poll_obj["options"][opt]:
            poll_obj["options"][opt].remove(uid)
    poll_obj["options"][options[opt_idx]].append(uid)
    save(d)

    kb, total = [], 0
    for i, opt in enumerate(options):
        cnt = len(poll_obj["options"][opt])
        total += cnt
        mark = "✅ " if uid in poll_obj["options"][opt] else ""
        kb.append([InlineKeyboardButton(f"{mark}{opt}  ({cnt})", callback_data=f"poll_{poll_id}_{i}")])

    await q.edit_message_text(
        f"🗳 {poll_obj['question']}\nопрос от {poll_obj['author']}  •  голосов: {total}\n\n"
        "Нажми на вариант, чтобы проголосовать:",
        reply_markup=InlineKeyboardMarkup(kb),
    )


async def cmd_approve(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    pending = [x for x in d["dishes"] if not x["approved"]]
    save(d)

    if not pending:
        await update.message.reply_text("Все блюда утверждены или список пуст.\nТекущее меню: /menu")
        return

    await update.message.reply_text(f"✅ Утверждение блюд ({len(pending)}):")
    for dish in pending:
        score = len(dish["up"]) - len(dish["down"])
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ В меню", callback_data=f"appr_{dish['id']}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"rjct_{dish['id']}"),
        ]])
        await update.message.reply_text(
            f"🔲 {dish['name']}\n👍 {len(dish['up'])}   👎 {len(dish['down'])}"
            f"   (рейтинг: {'+' if score >= 0 else ''}{score})\n"
            f"предложил: {dish['author']}",
            reply_markup=kb,
        )


async def cb_approve(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    action, dish_id = q.data.split("_", 1)
    dish_id = int(dish_id)

    d = load()
    remember(d, q.from_user)
    dish = next((x for x in d["dishes"] if x["id"] == dish_id), None)
    if not dish:
        save(d)
        return

    if action == "appr":
        dish["approved"] = True
        if dish["name"] not in d["menu"]:
            d["menu"].append(dish["name"])
        save(d)
        await q.edit_message_text(f"✅ {dish['name']} — добавлено в меню!")
    else:
        dish["approved"] = False
        if dish["name"] in d["menu"]:
            d["menu"].remove(dish["name"])
        save(d)
        await q.edit_message_text(f"❌ {dish['name']} — отклонено.")


async def cmd_menu(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["menu"]:
        await update.message.reply_text(
            "Меню пока пустое.\n\nУтверди блюда через /approve или добавь через /suggest"
        )
        return

    header = "🏁 ФИНАЛЬНОЕ МЕНЮ 🥂" if d["finalized"] else "📋 Текущее меню"
    items = "\n".join(f"🎄  {i}" for i in d["menu"])
    hint = "" if d["finalized"] else "\n\nЗакрыть меню: /finalize"
    await update.message.reply_text(f"{header}\n\n{items}\n\nИтого: {len(d['menu'])} блюд{hint}")


async def cmd_finalize(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)

    if d["finalized"]:
        save(d)
        await update.message.reply_text("Меню уже финализировано! 🏁")
        return

    d["finalized"] = True
    save(d)

    if d["menu"]:
        items = "\n".join(f"🎄  {i}" for i in d["menu"])
        text = f"🏁 Меню закрыто! С Новым годом! 🥂🎆\n\n{items}\n\nВкусного вам стола!"
    else:
        text = "🏁 Меню финализировано (список пустой)."
    await update.message.reply_text(text)


# ══════════════════════════════════════════════════════════════════════════════
#  РАЗДЕЛЫ — «кто что будет есть / пить»
#  Создание: /cat Мясо | Курица | Свинина
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_cat(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)

    parts = [p.strip() for p in " ".join(ctx.args).split("|") if p.strip()]
    if len(parts) < 2:
        save(d)
        await update.message.reply_text(
            "Формат: /cat Название раздела | Вариант 1 | Вариант 2\n\n"
            "Примеры:\n"
            "/cat Мясо | Курица | Свинина\n"
            "/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью\n"
            "/cat Гарнир | Пюре | Отварная | Запечённая"
        )
        return

    cat_name, items = parts[0], parts[1:]
    existing = next((c for c in d["cats"] if c["name"].lower() == cat_name.lower()), None)

    if existing:
        have = [i["name"].lower() for i in existing["items"]]
        for it in items:
            if it.lower() not in have:
                existing["items"].append({"name": it, "users": []})
        cat = existing
        msg = f"➕ Варианты добавлены в раздел «{cat_name}»"
    else:
        cat = {
            "id": next_id(d),
            "name": cat_name,
            "items": [{"name": it, "users": []} for it in items],
        }
        d["cats"].append(cat)
        msg = f"✅ Раздел «{cat_name}» создан"

    save(d)
    await update.message.reply_text(msg + "\n\nОтметить свой выбор: /cats")


def cat_text(d: dict, cat: dict) -> str:
    lines = [f"🍽 РАЗДЕЛ: {cat['name']}", "Отметь, что будешь есть/пить — всё остальное всё равно будет на столе.", ""]
    for it in cat["items"]:
        n = len(it["users"])
        people = who_string(d, it["users"]) if n else "никто пока не выбрал"
        lines.append(f"{'🟢' if n else '⚪'} {it['name']} — {n}: {people}")
    return "\n".join(lines)


def cat_kb(cat: dict) -> InlineKeyboardMarkup:
    rows, row = [], []
    for i, it in enumerate(cat["items"]):
        n = len(it["users"])
        row.append(InlineKeyboardButton(f"{it['name']} ({n})", callback_data=f"pref:{cat['id']}:{i}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(rows)


async def cmd_cats(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["cats"]:
        await update.message.reply_text(
            "Разделов пока нет.\n\nСоздай, например:\n"
            "/cat Мясо | Курица | Свинина\n"
            "/cat Алкоголь | Водка | Пиво | Шампанское | Текила | Не пью"
        )
        return

    target = " ".join(ctx.args).strip().lower()
    cats = d["cats"]
    if target:
        cats = [c for c in cats if target in c["name"].lower()]
        if not cats:
            await update.message.reply_text("Раздел не найден. /cats — все разделы")
            return

    for cat in cats:
        await update.message.reply_text(cat_text(d, cat), reply_markup=cat_kb(cat))


async def cb_pref(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    _, cat_id, idx = q.data.split(":")
    cat_id, idx = int(cat_id), int(idx)

    d = load()
    remember(d, q.from_user)
    cat = next((c for c in d["cats"] if c["id"] == cat_id), None)
    if not cat or idx >= len(cat["items"]):
        save(d)
        return

    uid = q.from_user.id
    item = cat["items"][idx]
    if uid in item["users"]:
        item["users"].remove(uid)
    else:
        item["users"].append(uid)
    save(d)

    await q.edit_message_text(cat_text(d, cat), reply_markup=cat_kb(cat))


async def cmd_who(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["cats"]:
        await update.message.reply_text("Разделов пока нет. Создай: /cat Мясо | Курица | Свинина")
        return

    chunks = []
    for cat in d["cats"]:
        lines = [f"📌 {cat['name']}"]
        for it in cat["items"]:
            lines.append(f"  • {it['name']}: {who_string(d, it['users'])}")
        chunks.append("\n".join(lines))

    await update.message.reply_text("👥 КТО ЧТО ВЫБРАЛ\n\n" + "\n\n".join(chunks))


# ══════════════════════════════════════════════════════════════════════════════
#  ДЕНЬГИ
# ══════════════════════════════════════════════════════════════════════════════

def money_text(d: dict) -> str:
    m = d["money"]
    if not m["total"]:
        return (
            "💰 ДЕНЬГИ\n\nЕщё не посчитано.\n\n"
            "Задать: /money 5000 8 25.12\n"
            "(всего, человек, до какого числа — дата необязательна)\n\n"
            "Калькулятор: /calc 5000/8 или /calc 8*500"
        )

    paid = [u for u in m["paid"] if u in d["members"]]
    unpaid = [u for u in d["members"] if u not in m["paid"]]

    lines = [
        "💰 СКИДЫВАЕМСЯ",
        "",
        f"Всего нужно: {m['total']} ₽",
        f"Человек: {m['people']}",
        f"С каждого: {m['per']} ₽",
        "",
        f"✅ Сдали ({len(paid)}): {who_string(d, paid)}" if paid else "✅ Сдали: пока никто",
        f"❌ Не сдали ({len(unpaid)}): {who_string(d, unpaid)}" if unpaid else "❌ Не сдали: все сдали, красавцы!",
    ]
    dl = days_left(m["deadline"])
    if dl:
        lines += ["", dl]
    return "\n".join(lines)


def money_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "✅ Я скинул / снять отметку", callback_data="paid_toggle"
    )]])


async def cmd_money(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)

    raw = " ".join(ctx.args).replace("|", " ")
    nums = raw.split()

    if len(nums) >= 2:
        try:
            total = int(float(nums[0]))
            people = int(float(nums[1]))
        except ValueError:
            save(d)
            await update.message.reply_text(
                "Формат: /money 5000 8 25.12\n(всего, человек, дата — дата необязательна)"
            )
            return

        if people <= 0:
            save(d)
            await update.message.reply_text("Человек должно быть больше нуля.")
            return

        per = -(-total // people)  # округление вверх
        deadline = ""
        if len(nums) >= 3:
            dt = parse_deadline(nums[2])
            if dt:
                deadline = dt.strftime("%d.%m.%Y")
            else:
                save(d)
                await update.message.reply_text(
                    "Не понял дату. Пиши так: 25.12 или 25.12.2026"
                )
                return

        d["money"] = {
            "total": total,
            "people": people,
            "per": per,
            "deadline": deadline,
            "paid": [],
            "chat_id": update.effective_chat.id,
            "remind_time": d["money"].get("remind_time", ""),
        }
        save(d)

        extra = f"\n\nРазница от округления: {per * people - total} ₽."
        await update.message.reply_text(
            f"Считаем: {total} ₽ на {people} чел.\n"
            f"👉 С каждого: {per} ₽{extra}\n\n" + money_text(d),
            reply_markup=money_kb(),
        )
        return

    save(d)
    await update.message.reply_text(money_text(d), reply_markup=money_kb())


async def cb_paid(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    d = load()
    remember(d, q.from_user)
    m = d["money"]
    uid = str(q.from_user.id)

    if not m["total"]:
        save(d)
        await q.answer("Сначала задайте сумму: /money 5000 8", show_alert=True)
        return

    if uid in m["paid"]:
        m["paid"].remove(uid)
        await q.answer("Отметка снята")
    else:
        m["paid"].append(uid)
        await q.answer("Отмечено, что ты скинул 👍")

    save(d)
    await q.edit_message_text(money_text(d), reply_markup=money_kb())


async def cmd_calc(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    raw = " ".join(ctx.args).replace(" ", "")
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not raw:
        await update.message.reply_text("Примеры:\n/calc 5000/8 — сколько с человека\n/calc 8*500 — общая сумма")
        return

    try:
        if "/" in raw:
            a, b = raw.split("/", 1)
            a, b = float(a), float(b)
            if b == 0:
                raise ZeroDivisionError
            res = a / b
            text = f"{a:g} / {b:g} = {res:.2f}".rstrip("0").rstrip(".")
            rounded = -(-int(a) // int(b))
            text += f"\n\n👉 Округлить вверх: {rounded} ₽ с человека"
        elif "*" in raw:
            a, b = raw.split("*", 1)
            res = float(a) * float(b)
            text = f"{a} × {b} = {res:g}"
        else:
            await update.message.reply_text("Нужен знак / или *. Пример: /calc 5000/8")
            return
    except (ValueError, ZeroDivisionError):
        await update.message.reply_text("Не смог посчитать. Пример: /calc 5000/8")
        return

    await update.message.reply_text(text)


async def cmd_remind(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    m = d["money"]

    if not m["total"]:
        save(d)
        await update.message.reply_text("Сначала задай сумму: /money 5000 8 25.12")
        return

    unpaid = [u for u in d["members"] if u not in m["paid"]]
    save(d)

    if not unpaid:
        await update.message.reply_text("Все сдали! 🎉")
        return

    dl = days_left(m["deadline"])
    text = (
        f"🔔 НАПОМИНАНИЕ\n\n"
        f"Скинуться нужно по {m['per']} ₽.\n"
        f"{dl}\n\n"
        f"Ещё не сдали ({len(unpaid)}):\n" +
        "\n".join(f"  • {label(d, u)}" for u in unpaid) +
        "\n\nОтметить оплату: /money"
    )
    await update.message.reply_text(text)


async def cmd_auto(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    arg = " ".join(ctx.args).strip().lower()

    if arg in ("off", "выкл", "стоп"):
        d["money"]["remind_time"] = ""
        save(d)
        await update.message.reply_text("🔕 Автонапоминание выключено.")
        return

    if not arg:
        cur = d["money"].get("remind_time")
        save(d)
        await update.message.reply_text(
            f"Автонапоминание: {'каждый день в ' + cur if cur else 'выключено'}\n\n"
            "Включить: /auto 20:00\nВыключить: /auto off"
        )
        return

    try:
        hh, mm = arg.replace(".", ":").split(":")
        hh, mm = int(hh), int(mm)
        assert 0 <= hh < 24 and 0 <= mm < 60
    except (ValueError, AssertionError):
        save(d)
        await update.message.reply_text("Формат времени: /auto 20:00")
        return

    d["money"]["remind_time"] = f"{hh:02d}:{mm:02d}"
    d["money"]["chat_id"] = update.effective_chat.id
    save(d)
    schedule_reminder(ctx.application, update.effective_chat.id, hh, mm)
    await update.message.reply_text(
        f"⏰ Готово! Каждый день в {hh:02d}:{mm:02d} буду напоминать, кто не сдал.\n"
        "Выключить: /auto off"
    )


async def daily_reminder(context: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    m = d["money"]
    chat_id = m.get("chat_id")
    if not chat_id or not m["total"]:
        return
    unpaid = [u for u in d["members"] if u not in m["paid"]]
    if not unpaid:
        return

    dl = days_left(m["deadline"])
    text = (
        f"🔔 Напоминание: скинуться по {m['per']} ₽\n{dl}\n\n"
        f"Не сдали ({len(unpaid)}): " + who_string(d, unpaid) + "\n\nОтметить: /money"
    )
    try:
        await context.bot.send_message(chat_id, text)
    except Exception as e:
        logger.warning("Не смог отправить напоминание: %s", e)


def schedule_reminder(app, chat_id: int, hh: int, mm: int) -> None:
    jq = getattr(app, "job_queue", None)
    if not jq:
        logger.warning("JobQueue недоступен — автонапоминание не включится")
        return
    for job in jq.get_jobs_by_name("daily_remind"):
        job.schedule_removal()
    jq.run_daily(daily_reminder, time=dtime(hour=hh, minute=mm), name="daily_remind")


# ══════════════════════════════════════════════════════════════════════════════
#  ЧЕКЛИСТ ПОКУПОК
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_buy(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)

    raw = " ".join(ctx.args)
    items = [x.strip() for x in raw.replace("\n", ",").split(",") if x.strip()]
    if not items:
        save(d)
        await update.message.reply_text(
            "Что купить?\n\n/buy Мангал\n/buy Мангал, Уголь, Мясо"
        )
        return

    added = []
    for name in items:
        if any(s["name"].lower() == name.lower() for s in d["shop"]):
            continue
        d["shop"].append({"id": next_id(d), "name": name, "taken": False, "by": None})
        added.append(name)

    save(d)
    if added:
        await update.message.reply_text(
            "🛒 Добавлено в список: " + ", ".join(added) + "\n\nСмотреть: /shop"
        )
    else:
        await update.message.reply_text("Всё это уже есть в списке. /shop")


def shop_text(d: dict) -> str:
    if not d["shop"]:
        return "🛒 Список пуст.\n\nДобавь: /buy Мангал, Уголь, Мясо"

    done = [s for s in d["shop"] if s["taken"]]
    left = [s for s in d["shop"] if not s["taken"]]

    lines = [f"🛒 СПИСОК ЗАКУПОК  ({len(done)}/{len(d['shop'])} готово)", ""]
    if left:
        lines.append("КУПИТЬ:")
        for s in left:
            lines.append(f"  ⬜ {s['name']}")
    if done:
        lines += ["", "УЖЕ ВЗЯЛИ:"]
        for s in done:
            who = label(d, s["by"]) if s["by"] else ""
            lines.append(f"  ✅ {s['name']}" + (f" — {who}" if who else ""))
    return "\n".join(lines)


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


async def cmd_shop(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    save(d)

    if not d["shop"]:
        await update.message.reply_text(shop_text(d))
        return
    await update.message.reply_text(shop_text(d), reply_markup=shop_kb(d))


async def cb_shop(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    item_id = int(q.data.split(":")[1])
    d = load()
    remember(d, q.from_user)

    item = next((s for s in d["shop"] if s["id"] == item_id), None)
    if not item:
        save(d)
        return

    item["taken"] = not item["taken"]
    item["by"] = str(q.from_user.id) if item["taken"] else None
    save(d)
    await q.edit_message_text(shop_text(d), reply_markup=shop_kb(d))


async def cmd_shopclear(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)
    before = len(d["shop"])
    d["shop"] = [s for s in d["shop"] if not s["taken"]]
    save(d)
    await update.message.reply_text(f"🧹 Убрано отмеченного: {before - len(d['shop'])}. Осталось: {len(d['shop'])}")


# ══════════════════════════════════════════════════════════════════════════════
#  РОЛИ / ОБЯЗАННОСТИ
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_roles(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    remember(d, update.effective_user)

    parts = [p.strip() for p in " ".join(ctx.args).split("|") if p.strip()]

    if parts:
        added = []
        for name in parts:
            if any(r["name"].lower() == name.lower() for r in d["roles"]):
                continue
            d["roles"].append({"id": next_id(d), "name": name, "uid": None})
            added.append(name)
        save(d)
        if added:
            await update.message.reply_text(
                "🧹 Роли созданы: " + ", ".join(added) +
                "\n\nРазобрать: /roles"
            )
        else:
            await update.message.reply_text("Такие роли уже есть. /roles")
        return

    save(d)
    if not d["roles"]:
        await update.message.reply_text(
            "Ролей пока нет.\n\nСоздать:\n"
            "/roles Уборка у Казаха | Закупка еды | Готовка | Мангал"
        )
        return

    free = [r for r in d["roles"] if not r["uid"]]
    lines = ["🧹 ОБЯЗАННОСТИ", ""]
    for r in d["roles"]:
        if r["uid"]:
            lines.append(f"🔒 {r['name']} — {label(d, r['uid'])}")
        else:
            lines.append(f"🔓 {r['name']} — свободно")
    if not free:
        lines += ["", "Все роли разобраны 🎉"]
    await update.message.reply_text("\n".join(lines), reply_markup=role_kb(d))


def role_kb(d: dict) -> InlineKeyboardMarkup:
    rows = []
    for r in d["roles"]:
        if r["uid"]:
            rows.append([InlineKeyboardButton(f"🔓 Освободить: {r['name']}", callback_data=f"role:{r['id']}")])
        else:
            rows.append([InlineKeyboardButton(f"✋ Взять: {r['name']}", callback_data=f"role:{r['id']}")])
    return InlineKeyboardMarkup(rows)


async def cb_role(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()

    role_id = int(q.data.split(":")[1])
    d = load()
    remember(d, q.from_user)

    role = next((r for r in d["roles"] if r["id"] == role_id), None)
    if not role:
        save(d)
        return

    uid = q.from_user.id
    if role["uid"] == uid:
        role["uid"] = None
        msg = "Ты освободил роль"
    elif role["uid"] is None:
        role["uid"] = uid
        msg = f"Ты взял роль: {role['name']}"
    elif role["uid"] == str(uid):
        role["uid"] = None
        msg = "Ты освободил роль"
    else:
        save(d)
        await q.answer(f"Занято: {label(d, role['uid'])}", show_alert=True)
        return

    save(d)

    lines = ["🧹 ОБЯЗАННОСТИ", ""]
    for r in d["roles"]:
        lines.append(f"🔒 {r['name']} — {label(d, r['uid'])}" if r["uid"]
                     else f"🔓 {r['name']} — свободно")
    await q.edit_message_text("\n".join(lines), reply_markup=role_kb(d))
    await q.answer(msg)


# ══════════════════════════════════════════════════════════════════════════════
#  СБРОС
# ══════════════════════════════════════════════════════════════════════════════

async def cmd_reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    if " ".join(ctx.args).strip().lower() not in ("да", "yes", "подтверждаю"):
        save(d)
        await update.message.reply_text(
            "⚠️ Это удалит ВСЁ: блюда, разделы, деньги, чеклист, роли.\n\n"
            "Если точно уверен — напиши: /reset да"
        )
        return
    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    jq = getattr(ctx.application, "job_queue", None)
    if jq:
        for job in jq.get_jobs_by_name("daily_remind"):
            job.schedule_removal()
    await update.message.reply_text("🗑 Всё сброшено. Начинаем заново!\n\n/start")


# ══════════════════════════════════════════════════════════════════════════════
#  ОШИБКИ И ЗАПУСК
# ══════════════════════════════════════════════════════════════════════════════

async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Ошибка при обработке:", exc_info=context.error)


async def post_init(app) -> None:
    d = load()
    m = d["money"]
    if m.get("remind_time") and m.get("chat_id"):
        try:
            hh, mm = m["remind_time"].split(":")
            schedule_reminder(app, m["chat_id"], int(hh), int(mm))
            logger.info("Автонапоминание восстановлено: %s", m["remind_time"])
        except Exception as e:
            logger.warning("Не смог восстановить напоминание: %s", e)


def main() -> None:
    if not TOKEN:
        print("❌ Нет токена! Задай переменную окружения BOT_TOKEN")
        return

    print(f"📁 Данные: {DATA_FILE}")

    app = Application.builder().token(TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))

    # блюда
    app.add_handler(CommandHandler("suggest", cmd_suggest))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("poll", cmd_poll))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("finalize", cmd_finalize))

    # разделы
    app.add_handler(CommandHandler("cat", cmd_cat))
    app.add_handler(CommandHandler("cats", cmd_cats))
    app.add_handler(CommandHandler("who", cmd_who))

    # деньги
    app.add_handler(CommandHandler("money", cmd_money))
    app.add_handler(CommandHandler("calc", cmd_calc))
    app.add_handler(CommandHandler("remind", cmd_remind))
    app.add_handler(CommandHandler("auto", cmd_auto))

    # чеклист
    app.add_handler(CommandHandler("buy", cmd_buy))
    app.add_handler(CommandHandler("shop", cmd_shop))
    app.add_handler(CommandHandler("shopclear", cmd_shopclear))

    # роли
    app.add_handler(CommandHandler("roles", cmd_roles))

    # сброс
    app.add_handler(CommandHandler("reset", cmd_reset))

    # кнопки
    app.add_handler(CallbackQueryHandler(cb_vote, pattern=r"^(up|dn)_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_poll, pattern=r"^poll_\d+_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_approve, pattern=r"^(appr|rjct)_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_pref, pattern=r"^pref:\d+:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_shop, pattern=r"^shop:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_role, pattern=r"^role:\d+$"))
    app.add_handler(CallbackQueryHandler(cb_paid, pattern=r"^paid_toggle$"))

    app.add_error_handler(on_error)

    print("🤖  Бот запущен!")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
