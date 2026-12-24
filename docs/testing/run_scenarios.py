"""Автоматический прогон: 28 ВЫДУМАННЫХ анкет проходят задания сайта.

Это проверка программы, а НЕ тест с людьми: мнений и оценок здесь нет.
Запуск: .venv/bin/python -m docs.testing.run_scenarios
"""

import csv
import io
import re
import tempfile
from pathlib import Path

from app.main import app
from core.dishes import DISHES
from core.profile import ALLERGIES, DISEASES
from core.recipes import load_products, load_recipes
from ml.paths import ROOT

RESULT = Path(__file__).parent / "scenarios.csv"
PHOTOS = ROOT / "data" / "web_photos"
BLOCKS = {"celiac": "gluten", "lactose": "milk"}  # болезнь → что нельзя
HOME = ["картофель", "лук", "морковь", "яйцо", "рис", "гречка", "помидор", "говядина", "молоко", "мука"]


def make_profiles():
    """9 анкет по одной аллергии, 6 по болезням, 9 с двумя аллергиями, 4 без ограничений здоровья."""
    allergies, diseases = list(ALLERGIES), list(DISEASES)
    profiles = [{"allergies": [name]} for name in allergies]
    profiles += [{"diseases": [name]} for name in diseases]
    profiles += [{"allergies": [name, allergies[(number + 1) % 9]]} for number, name in enumerate(allergies)]
    profiles += [{}, {"vegetarian": "1"}, {"halal": "1"}, {"vegetarian": "1", "halal": "1"}]
    for number, profile in enumerate(profiles):
        profile.update(age_group=["under14", "14-17", "18plus"][number % 3], spicy=["no", "medium", "hot"][number % 3],
                       cook_time=str([20, 40, 60, 120][number % 4]), health_consent="1",
                       login=f"scenario{number + 1}", password="test-only-123")
    return profiles


def send(site, address, data):
    site.get("/login")
    with site.session_transaction() as session:
        code = session["code"]
    return site.post(address, data={**data, "code": code}, follow_redirects=True).text


def forbidden(recipe, profile, products):
    """Проверяем отдельно от кода сайта: сами смотрим состав рецепта."""
    bad = set(profile.get("allergies", [])) | {BLOCKS[name] for name in profile.get("diseases", []) if name in BLOCKS}
    for name in recipe["ingredients"]:
        if bad & set(products[name]["allergens"]):
            return True
        if profile.get("vegetarian") and products[name]["group"] == "Мясо и рыба":
            return True
    return False


def run(number, profile, photo, products, recipes):
    site, label = app.test_client(), photo.rsplit("_", 1)[0]
    registered = "Что на тарелке" in send(site, "/register", profile)
    file = io.BytesIO((PHOTOS / f"{photo}.jpg").read_bytes())
    page = send(site, "/photo", {"photo": (file, "photo.jpg")})
    # Варианты — это ссылки до списка всех блюд, берём первые три
    variants = list(dict.fromkeys(re.findall(r"/dish/([\w-]+)", page)))[:3]
    diary = DISHES[label]["name"] in send(site, "/diary", {"dish": label, "grams": "200"})
    page = site.get("/recipes", query_string={"have": [name for name in HOME if name in products]}).text
    shown = set(re.findall(r'/recipe/([\w-]+)', page))
    danger = [recipe["name"] for recipe in recipes if recipe["id"] in shown and forbidden(recipe, profile, products)]
    limits = [ALLERGIES[name] for name in profile.get("allergies", [])] + [DISEASES[name] for name in profile.get("diseases", [])]
    limits += [word for key, word in [("vegetarian", "вегетарианство"), ("halal", "халяль")] if profile.get(key)]
    return {"сценарий": number, "анкета": " + ".join(limits) or "без ограничений", "регистрация": "да" if registered else "НЕТ",
            "фото": DISHES[label]["name"], "блюдо найдено": "сразу" if variants[0] == label else "среди трёх" if label in variants else "выбор из списка",
            "запись в дневник": "да" if diary else "НЕТ", "рецептов": len(shown), "опасных рецептов": len(danger)}


def main():
    products, recipes, profiles = load_products(), load_recipes(), make_profiles()
    # Каждое фото один раз; через одно, чтобы блюда были разными
    names = (PHOTOS / "chosen.txt").read_text(encoding="utf-8").split()
    photos = (names[::2] + names[1::2])[:len(profiles)]
    with tempfile.TemporaryDirectory() as folder:
        app.config["DATABASE"] = Path(folder) / "scenarios.db"  # настоящую базу не трогаем
        rows = [run(number, profile, photo, products, recipes)
                for number, (profile, photo) in enumerate(zip(profiles, photos), start=1)]
        app.config["DATABASE"] = None
    with open(RESULT, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(*row.values(), sep=" | ")


if __name__ == "__main__":
    main()
