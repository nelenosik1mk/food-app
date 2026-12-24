"""Считает КБЖУ блюд на 100 г по типовым рецептам и ингредиентам USDA.

Запуск: .venv/bin/python -m ml.build_nutrition
Читает data/ingredients.csv, data/dish_ingredients.csv (продукты, которых нет
на странице рецептов), data/vitamins.csv и data/dish_recipes.json, пишет data/nutrition.csv
"""

import csv
import json

from core.dishes import DISHES
from core.nutrition import NUTRIENTS, VITAMINS
from ml.paths import ROOT


def nutrients_per_100(recipe, ingredients):
    """Складывает питательные вещества и делит на вес готового блюда."""
    result = {}
    for nutrient in NUTRIENTS:
        total = 0
        for name, grams in recipe["ingredients"].items():
            value = ingredients[name][nutrient]
            if value == "":
                total = None  # у ингредиента нет данных, значит, нет и у блюда
                break
            total += float(value) * grams / 100
        result[nutrient] = "" if total is None else round(total / recipe["ready"] * 100, 1)
    for vitamin in VITAMINS:
        # У пяти продуктов USDA не знает часть витаминов. Складываем известное:
        # настоящее число может быть больше, но не меньше
        total = sum(float(ingredients[name][vitamin] or 0) * grams / 100
                    for name, grams in recipe["ingredients"].items())
        result[vitamin] = round(total / recipe["ready"] * 100, 2)
    return result


def main():
    data = ROOT / "data"
    ingredients = {}
    for name in ["ingredients.csv", "dish_ingredients.csv"]:
        with open(data / name, encoding="utf-8") as file:
            ingredients.update({row["name"]: row for row in csv.DictReader(file)})
    with open(data / "vitamins.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            ingredients[row["name"]].update(row)
    recipes = json.loads((data / "dish_recipes.json").read_text(encoding="utf-8"))

    with open(data / "nutrition.csv", "w", encoding="utf-8", newline="") as file:
        columns = ["dish", "name", *NUTRIENTS, *VITAMINS, "portion", "allergens", "pork", "source"]
        table = csv.DictWriter(file, columns)
        table.writeheader()
        for label, dish in DISHES.items():
            recipe = recipes[label]
            row = {"dish": label, "name": dish["name"], "portion": recipe["portion"],
                   "pork": "1" if recipe.get("pork") else ""}
            if recipe["ingredients"]:
                row.update(nutrients_per_100(recipe, ingredients))
                codes = ", ".join(ingredients[name]["fdc_id"] for name in recipe["ingredients"])
                row["source"] = f"Расчёт по типовому рецепту, USDA FDC: {codes}"
            else:
                row["source"] = "Нет данных: " + recipe["note"]
            allergens = set(recipe["allergens"])
            for name in recipe["ingredients"]:
                for allergen in filter(None, ingredients[name]["allergen"].split(";")):
                    allergens.add(allergen)
            row["allergens"] = ";".join(sorted(allergens))
            table.writerow(row)


if __name__ == "__main__":
    main()
