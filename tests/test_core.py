"""Тесты анкеты, расчёта КБЖУ и предупреждений."""

import pytest

from core.dishes import DISHES
from core.nutrition import add_up, check_grams, count_portion, load_nutrition
from core.profile import validate_profile
from core.safety import find_warnings, load_rules

GOOD = {"age_group": "14-17", "spicy": "no", "cook_time": "30"}
NUTRITION = load_nutrition()
RULES = load_rules()


def person(**answers):
    return validate_profile({**GOOD, "health_consent": "1", **answers})[0]


def test_good_profile():
    profile, errors = validate_profile(GOOD)
    assert errors == [] and profile["cook_time"] == 30


@pytest.mark.parametrize("bad", [
    {"cook_time": "abc"}, {"cook_time": ""}, {"cook_time": "-5"}, {"cook_time": "4"},
    {"cook_time": "241"}, {"age_group": "100"}, {"spicy": ""}, {"liked": "а" * 201}])
def test_bad_profile(bad):
    assert len(validate_profile({**GOOD, **bad})[1]) == 1


def test_empty_profile_does_not_crash():
    assert len(validate_profile({})[1]) == 3


def test_health_needs_consent():
    assert validate_profile({**GOOD, "allergies": ["milk"]})[1]
    assert not validate_profile({**GOOD, "allergies": ["milk"], "health_consent": "1"})[1]


@pytest.mark.parametrize("text", ["0", "-10", "abc", "", "3001", "nan", "inf"])
def test_bad_grams(text):
    grams, error = check_grams(text)
    assert grams is None and error


@pytest.mark.parametrize("text, answer", [("1", 1), ("3000", 3000), ("150,4", 150)])
def test_good_grams(text, answer):
    assert check_grams(text) == (answer, None)


def test_portion_formula():
    dish = {**NUTRITION["plov"], "kcal": 200.0}
    assert count_portion(dish, 250)["kcal"] == 500.0


def test_no_data_is_not_zero():
    portion = count_portion(NUTRITION["kymyz"], 200)
    assert portion["kcal"] is None
    total, unknown = add_up([portion, count_portion(NUTRITION["plov"], 100)])
    assert total["kcal"] == NUTRITION["plov"]["kcal"] and unknown == 1


def test_every_dish_has_nutrition():
    assert set(NUTRITION) == set(DISHES)


@pytest.mark.parametrize("dish", DISHES)
def test_every_allergen_is_reported(dish):
    allergens = NUTRITION[dish]["allergens"]
    for allergen in allergens:
        warnings = find_warnings(allergens, count_portion(NUTRITION[dish], 100),
                                 person(allergies=[allergen]), RULES)
        assert "danger" in [warning["level"] for warning in warnings]


def test_disease_rules():
    def texts(dish, grams, disease):
        portion = count_portion(NUTRITION[dish], grams)
        return [w["level"] for w in find_warnings(NUTRITION[dish]["allergens"], portion,
                                                   person(diseases=[disease]), RULES)]
    assert texts("chak-chak", 80, "diabetes") == ["warning"]
    assert texts("achichuk", 100, "diabetes") == []
    assert texts("plov", 300, "hypertension") == ["warning"]
    assert texts("manty", 100, "celiac") == ["danger"]
    assert texts("plov", 100, "celiac") == []
    assert texts("airan", 100, "lactose") == ["danger"]
    assert texts("kymyz", 100, "hypertension") == ["warning", "info"]


def test_every_rule_has_source():
    assert all(rule["link"].startswith("https://") for rule in RULES)


def test_unknown_dish_is_not_called_safe():
    portion = count_portion(NUTRITION["sheep-head"], 100)
    warnings = find_warnings([], portion, person(allergies=["milk"]), RULES)
    assert "неизвестен" in warnings[0]["text"]
