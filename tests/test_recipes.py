"""Тесты рецептов. Главный — ни один опасный рецепт не проходит фильтр."""

import itertools

import pytest

import cli
from core.product_classes import PRODUCT_CLASSES
from core.profile import ALLERGIES, DISEASES, validate_profile
from core.recipes import (MEAT, WEIGHT_HEALTH, WEIGHT_PRODUCTS, WEIGHT_TASTE, WEIGHT_TIME, check_recipe,
                          choose_recipes, count_recipe, is_mentioned, load_products, load_recipes)
from core.safety import load_rules

PRODUCTS, RECIPES, RULES = load_products(), load_recipes(), load_rules()
EVERYTHING = list(PRODUCTS)

# Записано отдельно от таблицы продуктов: если там забыли аллерген, тест это заметит
DANGEROUS = {
    "milk": ["молоко", "сыр", "творог", "кефир", "йогурт", "сметана", "сливочное"],
    "eggs": ["яйцо", "майонез"],
    "gluten": ["мука", "макароны", "хлеб", "лепёшка", "булгур", "ячмень", "тесто", "овсянка", "соевый соус"],
    "peanuts": ["арахис"], "nuts": ["орехи"], "fish": ["минтай", "лосось", "тунец"],
    "seafood": ["креветки"], "soy": ["тофу", "соевый"], "sesame": ["кунжут"],
}


def person(**answers):
    form = {"age_group": "14-17", "spicy": "medium", "cook_time": "60", "health_consent": "1"}
    return validate_profile({**form, **answers})[0]


def shown(profile):
    """Все рецепты, которые прошли фильтр."""
    return [recipe for recipe in RECIPES if not check_recipe(recipe, profile, PRODUCTS, RULES)]


def has(recipe, words):
    return any(word in name for name in recipe["ingredients"] for word in words)


@pytest.mark.parametrize("allergy", ALLERGIES)
def test_no_dangerous_recipe_passes(allergy):
    """Критичный тест: каждая аллергия и каждый рецепт."""
    profile = person(allergies=[allergy])
    assert any(has(recipe, DANGEROUS[allergy]) for recipe in RECIPES)
    for recipe in shown(profile):
        assert not has(recipe, DANGEROUS[allergy]), recipe["name"]
    for item in choose_recipes(EVERYTHING, profile, RECIPES, PRODUCTS, RULES)[0]:
        assert not has(item["recipe"], DANGEROUS[allergy])


@pytest.mark.parametrize("pair", list(itertools.combinations(ALLERGIES, 2)))
def test_two_allergies(pair):
    for recipe in shown(person(allergies=list(pair))):
        assert not has(recipe, DANGEROUS[pair[0]] + DANGEROUS[pair[1]])


def test_diseases():
    assert not any(has(recipe, DANGEROUS["gluten"]) for recipe in shown(person(diseases=["celiac"])))
    assert not any(has(recipe, DANGEROUS["milk"]) for recipe in shown(person(diseases=["lactose"])))
    for disease, nutrient, limit in [("diabetes", "sugar", 16.7), ("hypertension", "salt", 1.7), ("kidney", "salt", 1.7)]:
        for recipe in shown(person(diseases=[disease])):
            assert count_recipe(recipe, PRODUCTS, worst=True)[nutrient] <= limit


@pytest.mark.parametrize("restriction", [{"allergies": [a]} for a in ALLERGIES]
                         + [{"diseases": [d]} for d in DISEASES] + [{"vegetarian": "1"}])
def test_everyone_has_something_to_eat(restriction):
    assert len(shown(person(**restriction))) >= 5


def test_vegetarian():
    for recipe in shown(person(vegetarian="1")):
        assert all(PRODUCTS[name]["group"] != MEAT for name in recipe["ingredients"])


def test_unknown_product_is_not_safe():
    recipe = {**RECIPES[0], "ingredients": {"неизвестный соус": 10}}
    assert check_recipe(recipe, person(), PRODUCTS, RULES)
    assert choose_recipes(["рис"], person(), [recipe], PRODUCTS, RULES)[0] == []


@pytest.mark.parametrize("text, name", [("помидоры", "помидор"), ("Мёд", "мёд"), ("грибы", "шампиньоны"),
                                        ("рыба", "минтай"), ("говядина", "фарш говяжий"), ("бананы", "банан"),
                                        ("яблоки", "яблоко"), ("лук", "лук")])
def test_other_allergy_words(text, name):
    assert is_mentioned(PRODUCTS[name], text)
    for recipe in shown(person(other_allergy=text)):
        assert name not in recipe["ingredients"]


def test_words_do_not_match_everything():
    assert not is_mentioned(PRODUCTS["рис"], "курица")
    assert not is_mentioned(PRODUCTS["рис"], "")


def test_choice_and_explanation():
    have = ["гречка", "куриная грудка", "морковь", "лук"]
    found, enough, _ = choose_recipes(have, person(liked="курица"), RECIPES, PRODUCTS, RULES)
    assert enough and 3 <= len(found) <= 5
    assert found[0]["recipe"]["id"] == "grechka-chicken" and found[0]["missing"] == []
    assert any("любимое" in reason for reason in found[0]["why"])


def test_not_enough_products():
    found, enough, _ = choose_recipes(["уксус"], person(), RECIPES, PRODUCTS, RULES)
    assert not enough and found[0]["missing"]
    assert choose_recipes([], person(), RECIPES, PRODUCTS, RULES)[0] == []


def test_recipe_file():
    assert len(RECIPES) >= 60 and len({recipe["id"] for recipe in RECIPES}) == len(RECIPES)
    for recipe in RECIPES:
        assert len(recipe["steps"]) >= 2 and recipe["servings"] > 0
        assert set(recipe["ingredients"]) <= set(PRODUCTS), recipe["name"]
        assert 80 <= count_recipe(recipe, PRODUCTS)["kcal"] <= 1000, recipe["name"]


def test_weights():
    assert WEIGHT_PRODUCTS + WEIGHT_HEALTH + WEIGHT_TASTE + WEIGHT_TIME == pytest.approx(1)


def test_menu_repeats_question(monkeypatch, capsys):
    answers = iter(["abc", "", "-1", "99", "5"])
    monkeypatch.setattr("builtins.input", lambda text: next(answers))
    assert cli.ask_number("? ", 1, 10) == 5
    assert capsys.readouterr().out.count("Нужно целое число") == 4


def test_menu_exit(monkeypatch, capsys):
    answers = iter(["7", "3", "0"])
    monkeypatch.setattr("builtins.input", lambda text: next(answers))
    cli.main()
    assert "77.9" in capsys.readouterr().out


def test_every_seen_product_is_in_recipes():
    """Узнанный по фото продукт должен найтись в таблице и в рецептах."""
    used = {name for recipe in RECIPES for name in recipe["ingredients"]}
    assert set(PRODUCT_CLASSES) <= set(PRODUCTS) and set(PRODUCT_CLASSES) <= used
