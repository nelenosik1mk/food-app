"""Расчёт КБЖУ порции: значение на 100 г × граммы / 100."""

import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
NUTRIENTS = {"kcal": ("Калории", "ккал"), "protein": ("Белки", "г"), "fat": ("Жиры", "г"),
             "carbs": ("Углеводы", "г"), "fiber": ("Клетчатка", "г"),
             "sugar": ("Сахар", "г"), "salt": ("Соль", "г")}
# мкг — микрограмм, в 1000 раз меньше миллиграмма
VITAMINS = {"vit_a": ("Витамин A", "мкг"), "vit_c": ("Витамин C", "мг"), "vit_d": ("Витамин D", "мкг"),
            "vit_b12": ("Витамин B12", "мкг"), "folate": ("Фолаты (B9)", "мкг"),
            "calcium": ("Кальций", "мг"), "iron": ("Железо", "мг"), "magnesium": ("Магний", "мг"),
            "potassium": ("Калий", "мг"), "zinc": ("Цинк", "мг")}
ALL = {**NUTRIENTS, **VITAMINS}
MAX_GRAMS = 3000
SIZES = {"small": ("Маленькая", 0.7), "medium": ("Средняя", 1.0), "large": ("Большая", 1.4)}


def load_nutrition():
    """Читает таблицу блюд. Пустая ячейка — это None, то есть «нет данных»."""
    dishes = {}
    with open(DATA / "nutrition.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            for nutrient in ALL:
                row[nutrient] = float(row[nutrient]) if row[nutrient] else None
            row["portion"] = int(row["portion"])
            row["allergens"] = row["allergens"].split(";") if row["allergens"] else []
            dishes[row["dish"]] = row
    return dishes


def check_grams(text):
    """Проверяет вес. Возвращает (граммы, ошибка): одно из них всегда None."""
    text = str(text).strip().replace(",", ".")
    try:
        grams = float(text)
    except ValueError:
        return None, "Вес нужно написать числом, например 250."
    # Условие «не внутри границ» ловит и отрицательные числа, и nan
    if not 1 <= grams <= MAX_GRAMS:
        return None, f"Вес — от 1 до {MAX_GRAMS} граммов."
    return round(grams), None


def count_portion(dish, grams):
    """КБЖУ порции. Нет данных — остаётся None, а не 0."""
    result = {}
    for nutrient in ALL:
        value = dish[nutrient]
        # Витамина B12 нужно всего 2,4 мкг, поэтому витамины округляем точнее
        digits = 2 if nutrient in VITAMINS else 1
        result[nutrient] = None if value is None else round(value * grams / 100, digits)
    return result


def add_up(portions):
    """Сумма за день и число порций, у которых данных не было."""
    total = {nutrient: 0 for nutrient in ALL}
    unknown = 0
    for portion in portions:
        if portion["kcal"] is None:
            unknown += 1
        for nutrient in ALL:
            if portion[nutrient] is not None:
                total[nutrient] += portion[nutrient]
    return {nutrient: round(value, 1) for nutrient, value in total.items()}, unknown
