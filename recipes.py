"""Рецептурная база: ингредиенты на 1 человека для новогодних блюд."""

import math


def norm(s: str) -> str:
    return " ".join(str(s).lower().replace("ё", "е").split())


# kw — ключевые слова для поиска в названии блюда (по ним матчим)
# items — на ОДНОГО человека: amount + unit (г / мл / шт)
RECIPE_BOOK = [
    {
        "name": "Салат Оливье",
        "kw": ["оливье"],
        "items": [
            {"name": "Картофель", "amount": 100, "unit": "г"},
            {"name": "Морковь", "amount": 40, "unit": "г"},
            {"name": "Яйца", "amount": 1, "unit": "шт"},
            {"name": "Колбаса варёная", "amount": 60, "unit": "г"},
            {"name": "Горошек консервированный", "amount": 40, "unit": "г"},
            {"name": "Огурцы солёные", "amount": 40, "unit": "г"},
            {"name": "Майонез", "amount": 30, "unit": "г"},
            {"name": "Лук репчатый", "amount": 10, "unit": "г"},
        ],
    },
    {
        "name": "Селёдка под шубой",
        "kw": ["под шубой", "шуба", "селедка"],
        "items": [
            {"name": "Сельдь", "amount": 50, "unit": "г"},
            {"name": "Картофель", "amount": 80, "unit": "г"},
            {"name": "Морковь", "amount": 40, "unit": "г"},
            {"name": "Свёкла", "amount": 70, "unit": "г"},
            {"name": "Лук репчатый", "amount": 15, "unit": "г"},
            {"name": "Яйца", "amount": 1, "unit": "шт"},
            {"name": "Майонез", "amount": 40, "unit": "г"},
        ],
    },
    {
        "name": "Винегрет",
        "kw": ["винегрет"],
        "items": [
            {"name": "Свёкла", "amount": 70, "unit": "г"},
            {"name": "Картофель", "amount": 60, "unit": "г"},
            {"name": "Морковь", "amount": 40, "unit": "г"},
            {"name": "Огурцы солёные", "amount": 30, "unit": "г"},
            {"name": "Горошек консервированный", "amount": 20, "unit": "г"},
            {"name": "Лук репчатый", "amount": 10, "unit": "г"},
            {"name": "Масло растительное", "amount": 10, "unit": "мл"},
        ],
    },
    {
        "name": "Салат крабовый",
        "kw": ["крабов"],
        "items": [
            {"name": "Крабовые палочки", "amount": 60, "unit": "г"},
            {"name": "Кукуруза консервированная", "amount": 40, "unit": "г"},
            {"name": "Яйца", "amount": 1, "unit": "шт"},
            {"name": "Рис", "amount": 20, "unit": "г"},
            {"name": "Огурцы свежие", "amount": 30, "unit": "г"},
            {"name": "Майонез", "amount": 25, "unit": "г"},
        ],
    },
    {
        "name": "Салат Цезарь",
        "kw": ["цезарь"],
        "items": [
            {"name": "Куриное филе", "amount": 80, "unit": "г"},
            {"name": "Салат айсберг", "amount": 60, "unit": "г"},
            {"name": "Помидоры черри", "amount": 40, "unit": "г"},
            {"name": "Сыр пармезан", "amount": 15, "unit": "г"},
            {"name": "Сухарики", "amount": 20, "unit": "г"},
            {"name": "Соус Цезарь", "amount": 25, "unit": "г"},
        ],
    },
    {
        "name": "Греческий салат",
        "kw": ["греческ"],
        "items": [
            {"name": "Помидоры", "amount": 70, "unit": "г"},
            {"name": "Огурцы свежие", "amount": 60, "unit": "г"},
            {"name": "Перец болгарский", "amount": 40, "unit": "г"},
            {"name": "Сыр фета", "amount": 40, "unit": "г"},
            {"name": "Оливки", "amount": 25, "unit": "г"},
            {"name": "Масло оливковое", "amount": 10, "unit": "мл"},
        ],
    },
    {
        "name": "Мясо по-французски",
        "prio": 3,
        "kw": ["по-французски", "по французски"],
        "items": [
            {"name": "Свинина (карбонад)", "amount": 150, "unit": "г"},
            {"name": "Картофель", "amount": 150, "unit": "г"},
            {"name": "Лук репчатый", "amount": 30, "unit": "г"},
            {"name": "Сыр твёрдый", "amount": 40, "unit": "г"},
            {"name": "Майонез", "amount": 30, "unit": "г"},
        ],
    },
    {
        "name": "Шашлык свиной",
        "kw": ["шашлык", "мангал"],
        "items": [
            {"name": "Свинина (шея)", "amount": 250, "unit": "г"},
            {"name": "Лук репчатый", "amount": 50, "unit": "г"},
            {"name": "Уголь для мангала", "amount": 70, "unit": "г"},
        ],
    },
    {
        "name": "Курица запечённая",
        "kw": ["куриц", "курочк", "куриное"],
        "items": [
            {"name": "Курица", "amount": 350, "unit": "г"},
            {"name": "Масло растительное", "amount": 10, "unit": "мл"},
            {"name": "Специи для курицы", "amount": 3, "unit": "г"},
        ],
    },
    {
        "name": "Утка запечённая",
        "kw": ["утка", "утиная", "гусь"],
        "items": [
            {"name": "Утка", "amount": 400, "unit": "г"},
            {"name": "Яблоки", "amount": 60, "unit": "г"},
            {"name": "Специи", "amount": 3, "unit": "г"},
        ],
    },
    {
        "name": "Пюре картофельное",
        "prio": 3,
        "kw": ["пюре"],
        "items": [
            {"name": "Картофель", "amount": 200, "unit": "г"},
            {"name": "Молоко", "amount": 40, "unit": "мл"},
            {"name": "Масло сливочное", "amount": 15, "unit": "г"},
        ],
    },
    {
        "name": "Картофель запечённый",
        "prio": 3,
        "kw": ["запечен", "запечён"],
        "items": [
            {"name": "Картофель", "amount": 220, "unit": "г"},
            {"name": "Масло растительное", "amount": 10, "unit": "мл"},
            {"name": "Специи", "amount": 2, "unit": "г"},
        ],
    },
    {
        "name": "Картофель отварной",
        "kw": ["картош", "картофел"],
        "items": [
            {"name": "Картофель", "amount": 200, "unit": "г"},
            {"name": "Масло сливочное", "amount": 10, "unit": "г"},
            {"name": "Укроп", "amount": 5, "unit": "г"},
        ],
    },
    {
        "name": "Плов",
        "kw": ["плов"],
        "items": [
            {"name": "Рис", "amount": 80, "unit": "г"},
            {"name": "Свинина или говядина", "amount": 100, "unit": "г"},
            {"name": "Морковь", "amount": 60, "unit": "г"},
            {"name": "Лук репчатый", "amount": 30, "unit": "г"},
            {"name": "Масло растительное", "amount": 15, "unit": "мл"},
        ],
    },
    {
        "name": "Грибы жареные",
        "kw": ["гриб", "шампиньон"],
        "items": [
            {"name": "Шампиньоны", "amount": 150, "unit": "г"},
            {"name": "Лук репчатый", "amount": 20, "unit": "г"},
            {"name": "Масло растительное", "amount": 15, "unit": "мл"},
            {"name": "Сметана", "amount": 20, "unit": "г"},
        ],
    },
    {
        "name": "Холодец",
        "kw": ["холодец", "студень"],
        "items": [
            {"name": "Говядина на кости", "amount": 200, "unit": "г"},
            {"name": "Лук репчатый", "amount": 20, "unit": "г"},
            {"name": "Морковь", "amount": 20, "unit": "г"},
            {"name": "Чеснок", "amount": 5, "unit": "г"},
            {"name": "Лавровый лист", "amount": 0.2, "unit": "г"},
        ],
    },
    {
        "name": "Шарлотка",
        "kw": ["шарлотк", "яблочный пирог"],
        "items": [
            {"name": "Яблоки", "amount": 150, "unit": "г"},
            {"name": "Мука", "amount": 60, "unit": "г"},
            {"name": "Сахар", "amount": 60, "unit": "г"},
            {"name": "Яйца", "amount": 1, "unit": "шт"},
        ],
    },
    {
        "name": "Блины",
        "kw": ["блин"],
        "items": [
            {"name": "Мука", "amount": 40, "unit": "г"},
            {"name": "Молоко", "amount": 80, "unit": "мл"},
            {"name": "Яйца", "amount": 1, "unit": "шт"},
            {"name": "Масло растительное", "amount": 5, "unit": "мл"},
        ],
    },
    {
        "name": "Бутерброды с икрой",
        "kw": ["бутерброд", "икр"],
        "items": [
            {"name": "Хлеб (багет)", "amount": 40, "unit": "г"},
            {"name": "Икра красная", "amount": 20, "unit": "г"},
            {"name": "Масло сливочное", "amount": 10, "unit": "г"},
        ],
    },
    {
        "name": "Тарталетки с икрой",
        "kw": ["тарталетк"],
        "items": [
            {"name": "Тарталетки", "amount": 2, "unit": "шт"},
            {"name": "Икра красная", "amount": 15, "unit": "г"},
            {"name": "Сыр творожный", "amount": 15, "unit": "г"},
        ],
    },
    {
        "name": "Нарезка овощная",
        "prio": 2,
        "kw": ["овощная нарезка", "нарезка овощ", "овощи"],
        "items": [
            {"name": "Помидоры", "amount": 60, "unit": "г"},
            {"name": "Огурцы свежие", "amount": 60, "unit": "г"},
            {"name": "Перец болгарский", "amount": 40, "unit": "г"},
            {"name": "Зелень", "amount": 10, "unit": "г"},
        ],
    },
    {
        "name": "Нарезка сырная",
        "prio": 2,
        "kw": ["сырная нарезка", "нарезка сыр", "сыры"],
        "items": [
            {"name": "Сыр твёрдый", "amount": 30, "unit": "г"},
            {"name": "Сыр с плесенью", "amount": 20, "unit": "г"},
            {"name": "Виноград", "amount": 30, "unit": "г"},
        ],
    },
    {
        "name": "Нарезка мясная",
        "prio": 2,
        "kw": ["мясная нарезка", "нарезка мяс", "буженин", "колбасная"],
        "items": [
            {"name": "Буженина", "amount": 40, "unit": "г"},
            {"name": "Колбаса сырокопчёная", "amount": 30, "unit": "г"},
        ],
    },
    {
        "name": "Мандарины",
        "kw": ["мандарин"],
        "items": [
            {"name": "Мандарины", "amount": 300, "unit": "г"},
        ],
    },
    {
        "name": "Сырники",
        "kw": ["сырник"],
        "items": [
            {"name": "Творог", "amount": 100, "unit": "г"},
            {"name": "Яйца", "amount": 0.5, "unit": "шт"},
            {"name": "Мука", "amount": 20, "unit": "г"},
            {"name": "Сахар", "amount": 15, "unit": "г"},
        ],
    },
]


def find_recipe(custom: dict, dish_name: str):
    """Возвращает (список ингредиентов на 1 чел., источник) или (None, None)."""
    n = norm(dish_name)

    # сначала пользовательские рецепты — точное или частичное совпадение
    for key, items in (custom or {}).items():
        k = norm(key)
        if k and (k == n or k in n or n in k):
            return items, "свой рецепт"

    best = None
    for r in RECIPE_BOOK:
        prio = r.get("prio", 0)
        for kw in r["kw"]:
            kw_n = norm(kw)
            if not kw_n or kw_n not in n:
                continue
            score = prio * 100 + len(kw_n)
            if best is None or score > best[0]:
                best = (score, r["items"], r["name"])
    if best:
        return best[1], best[2]
    return None, None


def fmt_amount(amount: float, unit: str) -> str:
    if unit == "шт":
        return f"{max(1, math.ceil(amount))} шт"

    if unit == "г":
        if amount >= 1000:
            kg = round(amount / 1000, 2)
            return f"{kg:g} кг".replace(".", ",")
        return f"{max(1, round(amount))} г"

    if unit == "мл":
        if amount >= 1000:
            l = round(amount / 1000, 2)
            return f"{l:g} л".replace(".", ",")
        return f"{max(1, round(amount))} мл"

    return f"{amount:g} {unit}"


def parse_custom_recipe(raw: str):
    """
    'Ингредиент:200:г | Ингредиент:1:шт' -> список ингредиентов на 1 человека.
    Если единица не указана — граммы.
    """
    items = []
    for chunk in raw.split("|"):
        chunk = chunk.strip()
        if not chunk:
            continue
        parts = [p.strip() for p in chunk.replace(":", "|").split("|") if p.strip()]
        if len(parts) < 2:
            continue
        name = parts[0]
        try:
            amount = float(parts[1].replace(",", "."))
        except ValueError:
            continue
        unit = parts[2].lower() if len(parts) > 2 else "г"
        if unit in ("шт", "штук", "шт.", "ш"):
            unit = "шт"
        elif unit in ("гр", "грамм", "граммов", "г"):
            unit = "г"
        elif unit in ("мл", "миллилитр", "миллилитров"):
            unit = "мл"
        items.append({"name": name, "amount": amount, "unit": unit})
    return items
