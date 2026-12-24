"""Дневные нормы, витамины и серия дней."""

import datetime

import pytest

from core.goals import count_goals, count_streak, is_day_done
from core.nutrition import ALL, VITAMINS, load_nutrition
from core.recipes import count_recipe, load_products, load_recipes

TODAY = datetime.date(2026, 12, 24)
TEEN = {"age_group": "14-17", "sex": "", "diseases": []}


def days_ago(*numbers):
    return {TODAY - datetime.timedelta(days=number) for number in numbers}


@pytest.mark.parametrize("done, answer", [
    ((), 0), ((0,), 1), ((1, 2), 2), ((0, 1, 2), 3), ((0, 2, 3), 1), ((2, 3), 0)])
def test_streak(done, answer):
    assert count_streak(days_ago(*done), TODAY) == answer


def test_goals_by_age_and_sex():
    assert count_goals({**TEEN, "sex": "male"})["iron"] == 11
    assert count_goals({**TEEN, "sex": "female"})["iron"] == 15
    assert count_goals(TEEN)["iron"] == 13  # пол не указан — середина
    # Белки, жиры и углеводы вместе дают все калории
    goals = count_goals(TEEN)
    assert goals["protein"] * 4 + goals["fat"] * 9 + goals["carbs"] * 4 == pytest.approx(goals["kcal"], rel=0.01)


def test_old_profile_without_sex_works():
    assert count_goals({"age_group": "18plus", "diseases": []})["kcal"] == 2400


def test_kidney_has_no_protein_goal():
    goals = count_goals({**TEEN, "diseases": ["kidney"]})
    assert "protein" not in goals and "potassium" not in goals
    assert is_day_done({name: 9999 for name in ALL}, goals)


def test_day_done():
    goals = count_goals(TEEN)
    full = {name: goals.get(name, 0) for name in ALL}
    assert is_day_done(full, goals)
    assert not is_day_done({**full, "protein": goals["protein"] * 0.79}, goals)
    assert not is_day_done({**full, **{name: 0 for name in list(VITAMINS)[:6]}}, goals)
    assert is_day_done({**full, **{name: 0 for name in list(VITAMINS)[:5]}}, goals)


def test_vitamins_are_known():
    for dish in load_nutrition().values():
        # Нет калорий — нет и витаминов: ноль тут был бы неправдой
        assert all((dish[name] is None) == (dish["kcal"] is None) for name in VITAMINS), dish["name"]
    products = load_products()
    for recipe in load_recipes():
        assert all(count_recipe(recipe, products)[name] is not None for name in VITAMINS)
