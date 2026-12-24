"""Проверка блюда по анкете. Решает только код, без нейросетей."""

import csv
from pathlib import Path

from core.profile import ALLERGIES, DISEASES

RULES_FILE = Path(__file__).parent.parent / "data" / "disease_rules.csv"


def load_rules():
    """Правила по заболеваниям. У каждого есть ссылка на источник."""
    with open(RULES_FILE, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def find_pork(dish, profile):
    """Для халала: предупреждаем, если в блюде бывает свинина."""
    if profile["halal"] and dish["pork"]:
        return [{"level": "danger", "text": "Халал: это блюдо часто готовят со свининой, уточните состав"}]
    return []


def find_warnings(allergens, portion, profile, rules):
    """Возвращает список предупреждений для человека с такой анкетой."""
    warnings = []
    # Калорий нет — значит, рецепта у нас нет и состав неизвестен.
    # Молчать нельзя: человек решит, что блюдо для него безопасно
    if portion["kcal"] is None and (profile["allergies"] or profile["diseases"]):
        warnings.append({"level": "warning", "text": "Состав этого блюда нам неизвестен, "
                         "проверить его по анкете полностью нельзя"})
    for allergy in profile["allergies"]:
        if allergy in allergens:
            warnings.append({"level": "danger", "text": f"Обычно содержит аллерген: {ALLERGIES[allergy].lower()}"})
    if profile["other_allergy"]:
        warnings.append({"level": "info", "text": f"Аллергию «{profile['other_allergy']}» "
                         "приложение проверить не может. Уточните состав"})

    for rule in rules:
        if rule["disease"] not in profile["diseases"]:
            continue
        if rule["kind"] == "allergen":
            broken = rule["target"] in allergens
        elif portion[rule["target"]] is None:
            warnings.append({"level": "info", "text": f"{DISEASES[rule['disease']]}: нет данных для проверки"})
            continue
        else:
            broken = portion[rule["target"]] > float(rule["limit"])
        if broken:
            level = "danger" if rule["kind"] == "allergen" else "warning"
            warnings.append({"level": level, "text": f"{DISEASES[rule['disease']]}. {rule['message']}",
                             "source": rule["source"], "link": rule["link"]})

    if "gastritis" in profile["diseases"]:
        warnings.append({"level": "info", "text": "Гастрит: единого правила питания нет, спросите врача"})
    return warnings
