"""Дневные нормы и серия дней. Нормы — средние для возраста, а не личный рацион."""

import datetime

from core.nutrition import VITAMINS

# Калории при средней активности: таблица FDA (по Dietary Guidelines for Americans),
# среднее по годам. https://www.fda.gov/media/112972/download
KCAL = {"under14": {"male": 2000, "female": 1850}, "14-17": {"male": 2650, "female": 2000},
        "18plus": {"male": 2700, "female": 2100}}

# Доля калорий и сколько ккал в 1 г. Доли внутри границ DRI для всех возрастов:
# белки 10–30 %, жиры 25–35 %, углеводы 45–65 %. https://www.ncbi.nlm.nih.gov/books/NBK208874/
SHARES = {"protein": (0.15, 4), "fat": (0.30, 9), "carbs": (0.55, 4)}
FIBER = 25  # г, ВОЗ
LIMITS = {"sugar": 50, "salt": 5}  # г, ВОЗ: это «не больше», а не цель

# Нормы DRI для 9–13, 14–18 и 19–30 лет: сначала мужчины, потом женщины
# Витамины: https://www.ncbi.nlm.nih.gov/books/NBK56068/table/summarytables.t2/
# Минералы: https://www.ncbi.nlm.nih.gov/books/NBK545442/table/appJ_tab3/
VITAMIN_GOALS = {
    "vit_a": {"under14": (600, 600), "14-17": (900, 700), "18plus": (900, 700)},
    "vit_c": {"under14": (45, 45), "14-17": (75, 65), "18plus": (90, 75)},
    "vit_d": {"under14": (15, 15), "14-17": (15, 15), "18plus": (15, 15)},
    "vit_b12": {"under14": (1.8, 1.8), "14-17": (2.4, 2.4), "18plus": (2.4, 2.4)},
    "folate": {"under14": (300, 300), "14-17": (400, 400), "18plus": (400, 400)},
    "calcium": {"under14": (1300, 1300), "14-17": (1300, 1300), "18plus": (1000, 1000)},
    "iron": {"under14": (8, 8), "14-17": (11, 15), "18plus": (8, 18)},
    "magnesium": {"under14": (240, 240), "14-17": (410, 360), "18plus": (400, 310)},
    "potassium": {"under14": (2500, 2300), "14-17": (3000, 2300), "18plus": (3400, 2600)},
    "zinc": {"under14": (8, 8), "14-17": (11, 9), "18plus": (11, 8)},
}
MAIN = ["kcal", "protein", "fat", "carbs"]

# Правило серии придумали мы. 80 %, а не 100 %: расчёт сам примерный.
# Половина витаминов: их норма — это среднее за много дней, а не за каждый
ENOUGH = 0.8
ENOUGH_VITAMINS = 0.5


def choose(male, female, sex):
    """Пол не указан — берём середину."""
    return {"male": male, "female": female}.get(sex, (male + female) / 2)


def count_goals(profile):
    """Сколько веществ нужно за день по возрасту и полу из анкеты."""
    age, sex = profile["age_group"], profile.get("sex")
    kcal = choose(KCAL[age]["male"], KCAL[age]["female"], sex)
    goals = {"kcal": round(kcal), "fiber": FIBER}
    for name, (share, energy) in SHARES.items():
        goals[name] = round(kcal * share / energy)
    for name, ages in VITAMIN_GOALS.items():
        goals[name] = round(choose(*ages[age], sex), 1)
    # При болезнях почек белок и калий часто ограничивает врач: цель тут опасна
    if "kidney" in profile["diseases"]:
        del goals["protein"], goals["potassium"]
    return goals


def is_day_done(total, goals):
    """Набраны КБЖУ и хотя бы половина витаминов и минералов."""
    for name in MAIN:
        if name in goals and total[name] < goals[name] * ENOUGH:
            return False
    names = [name for name in VITAMINS if name in goals]
    ready = [name for name in names if total[name] >= goals[name] * ENOUGH]
    return len(ready) >= len(names) * ENOUGH_VITAMINS


def count_streak(done_days, today):
    """Сколько дней подряд норма набрана. Сегодняшний день ещё идёт и серию не рвёт."""
    day = today if today in done_days else today - datetime.timedelta(days=1)
    streak = 0
    # while: заранее неизвестно, когда серия прервётся
    while day in done_days:
        streak += 1
        day -= datetime.timedelta(days=1)
    return streak
