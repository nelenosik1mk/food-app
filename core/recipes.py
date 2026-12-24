"""Подбор рецептов: сначала безопасность, потом оценка."""

import csv
import json
from pathlib import Path

from core.nutrition import ALL, NUTRIENTS, VITAMINS
from core.profile import ALLERGIES
from core.safety import find_warnings

DATA = Path(__file__).parent.parent / "data"

# Это есть почти на любой кухне, поэтому в «не хватает» не пишем
BASIC = ["соль", "масло подсолнечное"]
MEAT = "Мясо и рыба"
SPICY_ORDER = ["no", "medium", "hot"]

# Насколько важна каждая часть оценки (в сумме 1). Веса выбрали мы:
# продукты главнее всего, иначе придётся идти в магазин
WEIGHT_PRODUCTS = 0.5
WEIGHT_HEALTH = 0.25
WEIGHT_TASTE = 0.15
WEIGHT_TIME = 0.1

ENOUGH_PRODUCTS = 0.5  # меньше половины продуктов — рецепт «на докупить»
SHOW = 5

# Треть дневного ориентира ВОЗ: соль 5 г, сахар 50 г, клетчатка 25 г.
# https://www.who.int/news-room/fact-sheets/detail/healthy-diet
MAX_SALT, MAX_SUGAR, MIN_FIBER = 1.7, 16.7, 8.3


def load_products():
    """Продукты по названиям: состав на 100 г, аллергены, группа."""
    products = {}
    with open(DATA / "ingredients.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            for nutrient in NUTRIENTS:
                row[nutrient] = float(row[nutrient]) if row[nutrient] else None
            row["allergens"] = row["allergen"].split(";") if row["allergen"] else []
            products[row["name"]] = row
    with open(DATA / "vitamins.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["name"] in products:
                # Нет данных — считаем 0: сумма будет не больше настоящей
                products[row["name"]].update({name: float(row[name] or 0) for name in VITAMINS})
    return products


def load_recipes():
    return json.loads((DATA / "recipes.json").read_text(encoding="utf-8"))


def count_recipe(recipe, products, worst=False):
    """КБЖУ одной порции. Нет данных — None.

    worst=True нужен для проверки здоровья: если сахар неизвестен, берём
    худший случай. Сахар входит в углеводы, поэтому больше их быть не может.
    """
    total = {nutrient: 0 for nutrient in ALL}
    for name, grams in recipe["ingredients"].items():
        for nutrient in ALL:
            value = products[name][nutrient]
            if value is None and nutrient == "sugar" and worst:
                value = products[name]["carbs"]
            if value is None or total[nutrient] is None:
                total[nutrient] = None
            else:
                total[nutrient] += value * grams / 100
    return {nutrient: None if value is None else round(value / recipe["servings"], 2 if nutrient in VITAMINS else 1)
            for nutrient, value in total.items()}


def recipe_allergens(recipe, products):
    """Аллергены берём из состава, а не пишем вручную: так их нельзя забыть."""
    allergens = set()
    for name in recipe["ingredients"]:
        allergens.update(products[name]["allergens"])
    return sorted(allergens)


def is_mentioned(product, text):
    """Написал ли человек об этом продукте: «помидоры» подходит к «помидор»."""
    names = f"{product['name']} {product['words']}".lower().replace("ё", "е").split()
    for word in text.lower().replace("ё", "е").replace(",", " ").split():
        if len(word) < 3:
            continue
        # Окончания разные, поэтому сравниваем начала слов
        start = word[:max(3, min(5, len(word) - 1))]
        for name in names:
            if name.startswith(start):
                return True
    return False


def check_recipe(recipe, profile, products, rules):
    """Можно ли предлагать рецепт. Возвращает причины отказа: пусто — можно."""
    for name in recipe["ingredients"]:
        if name not in products:
            return [f"Не знаем состав продукта «{name}»"]

    reasons = []
    allergens = recipe_allergens(recipe, products)
    for allergy in profile["allergies"]:
        if allergy in allergens:
            reasons.append(f"Содержит аллерген: {ALLERGIES[allergy].lower()}")

    for name in recipe["ingredients"]:
        if profile["other_allergy"] and is_mentioned(products[name], profile["other_allergy"]):
            reasons.append(f"Вы указали аллергию, а здесь есть {name}")
        elif profile["vegetarian"] and products[name]["group"] == MEAT:
            reasons.append(f"Не вегетарианское: {name}")

    # Правила по заболеваниям те же, что и для блюд по фото.
    # Аллергии уже проверены выше, поэтому здесь убираем их из анкеты
    only_diseases = {**profile, "allergies": [], "other_allergy": ""}
    portion = count_recipe(recipe, products, worst=True)
    for warning in find_warnings(allergens, portion, only_diseases, rules):
        if warning["level"] in ("danger", "warning"):
            reasons.append(warning["text"])
    return reasons


def rate_recipe(recipe, have, profile, products):
    """Оценка от 0 до 1 и объяснение, из чего она сложилась."""
    needed = [name for name in recipe["ingredients"] if name not in BASIC]
    ready = [name for name in needed if name in have]
    missing = [name for name in needed if name not in have]
    share = len(ready) / len(needed)
    why = [f"есть {len(ready)} из {len(needed)} продуктов"]

    portion = count_recipe(recipe, products)
    worst = count_recipe(recipe, products, worst=True)
    health = 0
    if worst["salt"] <= MAX_SALT:
        health += 1
        why.append("немного соли")
    if worst["sugar"] <= MAX_SUGAR:
        health += 1
        why.append("немного сахара")
    if worst["fiber"] >= MIN_FIBER:
        health += 1
        why.append("много клетчатки")
    health /= 3

    taste = 0.5
    liked = [name for name in needed if is_mentioned(products[name], profile["liked"])]
    disliked = [name for name in needed if is_mentioned(products[name], profile["disliked"])]
    if disliked:
        taste = 0
        why.append("но есть нелюбимое: " + ", ".join(disliked))
    elif liked:
        taste = 1
        why.append("есть любимое: " + ", ".join(liked))
    if SPICY_ORDER.index(recipe["spicy"]) > SPICY_ORDER.index(profile["spicy"]):
        taste /= 2
        why.append("но острее, чем вы любите: острый перец можно не класть")

    if recipe["minutes"] <= profile["cook_time"]:
        time = 1
        why.append(f"готовить {recipe['minutes']} мин, вы просили до {profile['cook_time']}")
    else:
        time = profile["cook_time"] / recipe["minutes"]
        why.append(f"но готовить дольше, чем вы хотели: {recipe['minutes']} мин")

    score = (WEIGHT_PRODUCTS * share + WEIGHT_HEALTH * health
             + WEIGHT_TASTE * taste + WEIGHT_TIME * time)
    return {"recipe": recipe, "score": round(score, 3), "share": share, "ready": ready,
            "missing": missing, "why": why, "portion": portion}


def choose_recipes(have, profile, recipes, products, rules):
    """Возвращает (лучшие рецепты, хватает ли продуктов, сколько исключено)."""
    safe, excluded = [], 0
    # for, а не while: число рецептов известно заранее
    for recipe in recipes:
        if check_recipe(recipe, profile, products, rules):
            excluded += 1
            continue  # опасный рецепт до оценки не доходит
        safe.append(rate_recipe(recipe, have, profile, products))
    safe.sort(key=lambda item: item["score"], reverse=True)
    enough = [item for item in safe if item["share"] >= ENOUGH_PRODUCTS]
    if enough:
        return enough[:SHOW], True, excluded
    # Ничего не подошло: показываем, где меньше всего докупать
    close = sorted((item for item in safe if item["ready"]), key=lambda item: len(item["missing"]))
    return close[:3], False, excluded
