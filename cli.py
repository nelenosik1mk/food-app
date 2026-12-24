"""Меню в терминале. Запуск: .venv/bin/python cli.py"""

import json

from core.dishes import KITCHENS
from core.nutrition import check_grams, count_portion, load_nutrition
from core.profile import AGE_GROUPS, ALLERGIES, DISEASES, SPICY, validate_profile
from core.recipes import choose_recipes, load_products, load_recipes
from core.safety import load_rules
from ml.paths import REPORT


def ask_number(question, low, high):
    """Спрашивает целое число, пока ответ не будет правильным.

    while, а не for: заранее неизвестно, сколько раз человек ошибётся.
    """
    while True:
        text = input(question).strip()
        if text.isdecimal() and low <= int(text) <= high:
            return int(text)
        print(f"Нужно целое число от {low} до {high}.")


def ask_choice(question, options):
    """Показывает варианты с номерами и возвращает выбранный ключ."""
    keys = list(options)
    # for: вариантов известное количество
    for number, key in enumerate(keys, start=1):
        print(f"  {number}. {options[key]}")
    return keys[ask_number(question, 1, len(keys)) - 1]


def ask_several(question, options):
    """Можно выбрать несколько вариантов. 0 — закончить."""
    keys, chosen = list(options), []
    for number, key in enumerate(keys, start=1):
        print(f"  {number}. {options[key]}")
    number = ask_number(question + " (0 — дальше): ", 0, len(keys))
    while number != 0:
        if keys[number - 1] not in chosen:
            chosen.append(keys[number - 1])
        number = ask_number("Ещё (0 — дальше): ", 0, len(keys))
    return chosen


def recognize_photo():
    from core.recognizer import Recognizer  # сеть грузится долго, берём только здесь
    kitchen = ask_choice("Какая кухня? ", KITCHENS)
    path = input("Путь к фото: ").strip().strip("'\"")
    try:
        variants, sure, problem = Recognizer().recognize(path, kitchen)
    except (OSError, ValueError):
        print("Файл не открылся как фото.")
        return
    if problem:
        print(problem)
    print("Похоже на:" if sure else "Не уверен. Варианты:")
    dish = ask_choice("Какое блюдо верное? ", {item["dish"]: f"{item['name']} ({item['share']} %)" for item in variants})
    grams, error = check_grams(input("Вес порции, г: "))
    while error:
        print(error)
        grams, error = check_grams(input("Вес порции, г: "))
    kcal = count_portion(load_nutrition()[dish], grams)["kcal"]
    print("Калории: нет данных" if kcal is None else f"Калории: примерно {kcal:.0f} ккал")


def find_recipe():
    products = load_products()
    profile, errors = validate_profile({
        "age_group": ask_choice("Возраст: ", AGE_GROUPS),
        "spicy": ask_choice("Острота: ", SPICY),
        "cook_time": ask_number("Минут на готовку: ", 5, 240),
        "allergies": ask_several("Аллергия", ALLERGIES),
        "diseases": ask_several("Заболевание", DISEASES),
        "health_consent": True,  # здесь ничего не сохраняется
    })
    have = ask_several("Какие продукты есть", {name: name for name in products})
    found, enough, _ = choose_recipes(have, profile, load_recipes(), products, load_rules())
    if not enough:
        print("Из этих продуктов ничего не нашлось. Ближе всего:" if found else "Ничего не нашлось.")
    for item in found:
        print(f"\n{item['recipe']['name']}: {'; '.join(item['why'])}")
        if item["missing"]:
            print("Докупить:", ", ".join(item["missing"]))
    print("\nНе является медицинской рекомендацией. При аллергии проверьте состав продуктов.")


def show_metrics():
    test = json.loads((REPORT / "test.json").read_text(encoding="utf-8"))
    print(f"k = {test['k']}, фото в тесте: {test['фото в тесте']}")
    print(f"Верно с первого раза: {test['Top-1, %']} %, среди трёх: {test['Top-3, %']} %")


def main():
    actions = {"1": recognize_photo, "2": find_recipe, "3": show_metrics}
    answer = ""
    # while: меню работает, пока человек сам не выйдет
    while answer != "0":
        answer = input("\n1 — узнать блюдо, 2 — подобрать рецепт, 3 — точность модели, 0 — выход: ").strip()
        if answer in actions:
            actions[answer]()
        elif answer != "0":
            print("Введите 0, 1, 2 или 3.")


if __name__ == "__main__":
    main()
