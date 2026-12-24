"""Анкета пользователя: варианты ответов и проверка ввода."""

AGE_GROUPS = {"under14": "До 14 лет", "14-17": "14–17 лет", "18plus": "18 лет и старше"}
SEXES = {"female": "Женский", "male": "Мужской"}  # только для дневных норм, можно не указывать
ALLERGIES = {
    "milk": "Молоко", "eggs": "Яйца", "gluten": "Глютен", "peanuts": "Арахис", "nuts": "Орехи",
    "fish": "Рыба", "seafood": "Морепродукты", "soy": "Соя", "sesame": "Кунжут",
}
DISEASES = {
    "diabetes": "Диабет", "hypertension": "Гипертония", "celiac": "Целиакия",
    "lactose": "Непереносимость лактозы", "gastritis": "Гастрит", "kidney": "Болезни почек",
}
SPICY = {"no": "Не острое", "medium": "Немного острое", "hot": "Острое"}
MIN_TIME, MAX_TIME = 5, 240
MAX_TEXT = 200


def only_known(values, allowed):
    """Оставляет только варианты из списка: чужие значения отбрасываем."""
    return [value for value in values if value in allowed]


def validate_profile(form):
    """Проверяет анкету. Возвращает (анкета, список ошибок)."""
    errors = []

    if form.get("age_group") not in AGE_GROUPS:
        errors.append("Выберите возрастную группу.")
    if form.get("spicy") not in SPICY:
        errors.append("Выберите, насколько острую еду вы любите.")

    # Время пишет человек, поэтому там может оказаться что угодно
    cook_time = None
    text = str(form.get("cook_time", "")).strip()
    if not text.isdecimal():
        errors.append("Время на готовку — целое число минут, например 30.")
    elif not MIN_TIME <= int(text) <= MAX_TIME:
        errors.append(f"Время на готовку — от {MIN_TIME} до {MAX_TIME} минут.")
    else:
        cook_time = int(text)

    for field in ["liked", "disliked", "other_allergy"]:
        if len(form.get(field, "")) > MAX_TEXT:
            errors.append(f"Слишком длинный текст: не больше {MAX_TEXT} знаков.")
            break

    allergies = only_known(form.get("allergies", []), ALLERGIES)
    diseases = only_known(form.get("diseases", []), DISEASES)
    other_allergy = form.get("other_allergy", "").strip()
    # Данные о здоровье сохраняем только с отдельного согласия
    if (allergies or diseases or other_allergy) and not form.get("health_consent"):
        errors.append("Чтобы сохранить аллергии и заболевания, отметьте согласие "
                      "или уберите эти ответы.")

    profile = {
        "age_group": form.get("age_group"),
        "sex": form.get("sex") if form.get("sex") in SEXES else "", "allergies": allergies, "other_allergy": other_allergy,
        "diseases": diseases, "liked": form.get("liked", "").strip(),
        "disliked": form.get("disliked", "").strip(), "spicy": form.get("spicy"),
        "halal": bool(form.get("halal")), "vegetarian": bool(form.get("vegetarian")),
        "cook_time": cook_time, "health_consent": bool(form.get("health_consent")),
    }
    return profile, errors
