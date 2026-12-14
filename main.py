#!/usr/bin/env python3
"""
🎄 Новогоднее меню — Telegram бот
Согласуй стол с друзьями без споров!
"""

import json
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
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


# ─── Хранилище ────────────────────────────────────────────────────────────────

def load() -> dict:
    print(f"📁 Данные: {DATA_FILE}")
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {
        "dishes": [],   # предложения блюд
        "polls": [],    # опросы «вариант A или B»
        "menu": [],     # утверждённые блюда
        "finalized": False,
        "_id": 1,       # счётчик ID
    }


def save(d: dict) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# ─── Утилиты ──────────────────────────────────────────────────────────────────

def mention(user) -> str:
    if user.username:
        return f"@{user.username}"
    return user.first_name


def next_id(d: dict) -> int:
    nid = d["_id"]
    d["_id"] += 1
    return nid


# ─── /start ───────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "🎄 *Привет! Помогу согласовать новогодний стол с кентами.*\n\n"
        "*Как это работает:*\n"
        "1\\. Каждый предлагает блюда через /suggest\n"
        "2\\. Голосуете 👍/👎 в /list\n"
        "3\\. Создаёте опросы через /poll \\(пюре или отварная?\\)\n"
        "4\\. Утверждаете финальный список через /approve\n"
        "5\\. Финализируете меню через /finalize\n\n"
        "*Команды:*\n"
        "➕ `/suggest Салат Оливье` — предложить блюдо\n"
        "📋 `/list` — все предложения \\+ кнопки голосования\n"
        "🗳 `/poll Картошка \\| Пюре \\| Отварная` — опрос вариантов\n"
        "✅ `/approve` — утвердить блюда в меню\n"
        "📄 `/menu` — финальное меню\n"
        "🏁 `/finalize` — закрыть приём предложений\n"
        "🗑 `/reset` — начать заново"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")


# ─── /suggest ─────────────────────────────────────────────────────────────────

async def cmd_suggest(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    if d["finalized"]:
        await update.message.reply_text("🏁 Меню уже финализировано, новые предложения не принимаются.")
        return

    name = " ".join(ctx.args).strip()
    if not name:
        await update.message.reply_text(
            "Укажи название блюда:\n`/suggest Салат Оливье`",
            parse_mode="Markdown",
        )
        return

    # Проверка дублей (без учёта регистра)
    if any(x["name"].lower() == name.lower() for x in d["dishes"]):
        await update.message.reply_text(f"«{name}» уже есть в списке!")
        return

    dish = {
        "id": next_id(d),
        "name": name,
        "author": mention(update.effective_user),
        "author_id": update.effective_user.id,
        "up": [],
        "down": [],
        "approved": False,
    }
    d["dishes"].append(dish)
    save(d)

    await update.message.reply_text(
        f"✅ Добавлено: *{name}*\n"
        f"Используй /list чтобы посмотреть все предложения и проголосовать.",
        parse_mode="Markdown",
    )


# ─── /list ────────────────────────────────────────────────────────────────────

async def cmd_list(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()

    if not d["dishes"]:
        await update.message.reply_text(
            "Пока нет предложений.\n\nДобавь первым: `/suggest Оливье`",
            parse_mode="Markdown",
        )
        return

    await update.message.reply_text(
        f"📋 *Предложения* ({len(d['dishes'])} блюд):",
        parse_mode="Markdown",
    )

    for dish in d["dishes"]:
        status = "✅" if dish["approved"] else "🔲"
        text = (
            f"{status} *{dish['name']}*\n"
            f"👍 {len(dish['up'])}  👎 {len(dish['down'])}\n"
            f"_предложил: {dish['author']}_"
        )
        if d["finalized"]:
            markup = None
        else:
            markup = InlineKeyboardMarkup([[
                InlineKeyboardButton(f"👍  {len(dish['up'])}", callback_data=f"up_{dish['id']}"),
                InlineKeyboardButton(f"👎  {len(dish['down'])}", callback_data=f"dn_{dish['id']}"),
            ]])
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=markup)


# ─── Callback: 👍 / 👎 ────────────────────────────────────────────────────────

async def cb_vote(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    action, dish_id = query.data.split("_", 1)
    dish_id = int(dish_id)
    uid = query.from_user.id

    d = load()
    if d["finalized"]:
        await query.answer("Меню уже финализировано!", show_alert=True)
        return

    dish = next((x for x in d["dishes"] if x["id"] == dish_id), None)
    if not dish:
        return

    if action == "up":
        if uid in dish["up"]:
            dish["up"].remove(uid)          # повторный клик — снять голос
        else:
            dish["up"].append(uid)
            if uid in dish["down"]:
                dish["down"].remove(uid)
    else:  # dn
        if uid in dish["down"]:
            dish["down"].remove(uid)
        else:
            dish["down"].append(uid)
            if uid in dish["up"]:
                dish["up"].remove(uid)

    save(d)

    status = "✅" if dish["approved"] else "🔲"
    text = (
        f"{status} *{dish['name']}*\n"
        f"👍 {len(dish['up'])}  👎 {len(dish['down'])}\n"
        f"_предложил: {dish['author']}_"
    )
    markup = InlineKeyboardMarkup([[
        InlineKeyboardButton(f"👍  {len(dish['up'])}", callback_data=f"up_{dish['id']}"),
        InlineKeyboardButton(f"👎  {len(dish['down'])}", callback_data=f"dn_{dish['id']}"),
    ]])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=markup)


# ─── /poll ────────────────────────────────────────────────────────────────────

async def cmd_poll(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    if d["finalized"]:
        await update.message.reply_text("🏁 Меню финализировано.")
        return

    raw = " ".join(ctx.args)
    parts = [p.strip() for p in raw.split("|") if p.strip()]

    if len(parts) < 3:
        await update.message.reply_text(
            "Формат: `/poll Вопрос | Вариант 1 | Вариант 2 | ...`\n\n"
            "Пример:\n`/poll Картошка | Пюре | Отварная | Запечённая`",
            parse_mode="Markdown",
        )
        return

    question = parts[0]
    options = parts[1:]
    poll_id = next_id(d)

    poll_obj = {
        "id": poll_id,
        "question": question,
        "options": {opt: [] for opt in options},
        "author": mention(update.effective_user),
    }
    d["polls"].append(poll_obj)
    save(d)

    keyboard = [
        [InlineKeyboardButton(f"🗳  {opt}  (0)", callback_data=f"poll_{poll_id}_{i}")]
        for i, opt in enumerate(options)
    ]
    text = (
        f"🗳 *{question}*\n"
        f"_опрос от {mention(update.effective_user)}_\n\n"
        "Нажми на вариант, чтобы проголосовать:"
    )
    await update.message.reply_text(
        text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ─── Callback: опрос ──────────────────────────────────────────────────────────

async def cb_poll(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    parts = query.data.split("_")          # ["poll", poll_id, opt_idx]
    poll_id = int(parts[1])
    opt_idx = int(parts[2])
    uid = query.from_user.id

    d = load()
    if d["finalized"]:
        await query.answer("Меню финализировано!", show_alert=True)
        return

    poll_obj = next((p for p in d["polls"] if p["id"] == poll_id), None)
    if not poll_obj:
        return

    options = list(poll_obj["options"].keys())
    if opt_idx >= len(options):
        return

    chosen = options[opt_idx]

    # Убираем предыдущий голос
    for opt in options:
        if uid in poll_obj["options"][opt]:
            poll_obj["options"][opt].remove(uid)

    # Ставим новый
    poll_obj["options"][chosen].append(uid)
    save(d)

    # Пересобираем кнопки с числами
    keyboard = []
    for i, opt in enumerate(options):
        cnt = len(poll_obj["options"][opt])
        mark = "✅ " if uid in poll_obj["options"][opt] else ""
        keyboard.append([
            InlineKeyboardButton(
                f"{mark}{opt}  ({cnt})", callback_data=f"poll_{poll_id}_{i}"
            )
        ])

    total = sum(len(v) for v in poll_obj["options"].values())
    text = (
        f"🗳 *{poll_obj['question']}*\n"
        f"_опрос от {poll_obj['author']}  •  голосов: {total}_\n\n"
        "Нажми на вариант, чтобы проголосовать:"
    )
    await query.edit_message_text(
        text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ─── /approve ─────────────────────────────────────────────────────────────────

async def cmd_approve(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()
    pending = [x for x in d["dishes"] if not x["approved"]]

    if not pending:
        await update.message.reply_text(
            "Все блюда уже утверждены или список пуст.\n"
            "Текущее меню: /menu"
        )
        return

    await update.message.reply_text(
        f"✅ *Утверждение блюд* ({len(pending)} ожидают):",
        parse_mode="Markdown",
    )

    for dish in pending:
        score = len(dish["up"]) - len(dish["down"])
        sign = "+" if score >= 0 else ""
        text = (
            f"🔲 *{dish['name']}*\n"
            f"👍 {len(dish['up'])}  👎 {len(dish['down'])}  "
            f"_(рейтинг: {sign}{score})_\n"
            f"_предложил: {dish['author']}_"
        )
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ В меню", callback_data=f"appr_{dish['id']}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"rjct_{dish['id']}"),
        ]])
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=markup)


# ─── Callback: утверждение/отклонение ────────────────────────────────────────

async def cb_approve(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    action, dish_id = query.data.split("_", 1)
    dish_id = int(dish_id)

    d = load()
    dish = next((x for x in d["dishes"] if x["id"] == dish_id), None)
    if not dish:
        return

    if action == "appr":
        dish["approved"] = True
        if dish["name"] not in d["menu"]:
            d["menu"].append(dish["name"])
        save(d)
        await query.edit_message_text(
            f"✅ *{dish['name']}* добавлено в меню!", parse_mode="Markdown"
        )
    else:  # rjct
        dish["approved"] = False
        if dish["name"] in d["menu"]:
            d["menu"].remove(dish["name"])
        save(d)
        await query.edit_message_text(
            f"❌ *{dish['name']}* отклонено.", parse_mode="Markdown"
        )


# ─── /menu ────────────────────────────────────────────────────────────────────

async def cmd_menu(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()

    if not d["menu"]:
        await update.message.reply_text(
            "Меню пока пустое.\n\n"
            "Утверди блюда через /approve или добавь предложения через /suggest"
        )
        return

    header = "🏁 *ФИНАЛЬНОЕ МЕНЮ* 🥂" if d["finalized"] else "📋 *Текущее меню*"
    items = "\n".join(f"🎄  {item}" for item in d["menu"])
    footer = f"\n_Итого: {len(d['menu'])} блюд_"
    hint = "" if d["finalized"] else "\n\nЧтобы закрыть меню: /finalize"

    await update.message.reply_text(
        f"{header}\n\n{items}{footer}{hint}", parse_mode="Markdown"
    )


# ─── /finalize ────────────────────────────────────────────────────────────────

async def cmd_finalize(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = load()

    if d["finalized"]:
        await update.message.reply_text("Меню уже финализировано! 🏁")
        return

    d["finalized"] = True
    save(d)

    if d["menu"]:
        items = "\n".join(f"🎄  {item}" for item in d["menu"])
        text = f"🏁 *Меню закрыто! С Новым годом!* 🥂🎆\n\n{items}\n\n_Вкусного вам стола!_"
    else:
        text = "🏁 Меню финализировано (список пустой — самое время добавить что-нибудь!)."

    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /reset ───────────────────────────────────────────────────────────────────

async def cmd_reset(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if os.path.exists(DATA_FILE):
        os.remove(DATA_FILE)
    await update.message.reply_text(
        "🗑 Всё сброшено. Начинаем с чистого листа!\n\n/start"
    )


# ─── Запуск ───────────────────────────────────────────────────────────────────

def main() -> None:
    if not TOKEN:
        print("❌  Нет токена! Задай переменную окружения: BOT_TOKEN=твой_токен")
        print("    Пример: BOT_TOKEN=123456:ABC... python bot.py")
        return

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("suggest", cmd_suggest))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("poll", cmd_poll))
    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("finalize", cmd_finalize))
    app.add_handler(CommandHandler("reset", cmd_reset))

    app.add_handler(CallbackQueryHandler(cb_vote,    pattern=r"^(up|dn)_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_poll,    pattern=r"^poll_\d+_\d+$"))
    app.add_handler(CallbackQueryHandler(cb_approve, pattern=r"^(appr|rjct)_\d+$"))

    print("🤖  Бот запущен! Нажми Ctrl+C чтобы остановить.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
