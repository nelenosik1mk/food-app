"""Сайт «Умное питание». Запуск: .venv/bin/python -m app.main

С ключом --phone сайт виден с телефона в той же сети Wi-Fi.
"""

import base64
import datetime
import functools
import io
import json
import os
import secrets
import sys
import time

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from PIL import Image
from werkzeug.security import check_password_hash, generate_password_hash

from app import browser_store
from core import database, profile as anketa
from core.nutrition import NUTRIENTS, SIZES, VITAMINS, add_up, check_grams, count_portion, load_nutrition
from core.recipes import (BASIC, check_recipe, choose_recipes, count_recipe, load_products,
                          load_recipes, rate_recipe)
from core.goals import LIMITS, count_goals, count_streak, is_day_done
from core.product_classes import PRODUCT_CLASSES
from core.dishes import KITCHENS, kitchen_of
from core.recognizer import ProductRecognizer, Recognizer
from core.safety import find_pork, find_warnings, load_rules
from ml.paths import REPORT, ROOT

RANGE = 0.2  # вес на глаз неточный, поэтому показываем ещё и диапазон ±20 %
DAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=60 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax")
ONLINE = "VERCEL" in os.environ  # эту переменную ставит сам хостинг
if ONLINE:
    app.config["SESSION_COOKIE_SECURE"] = True  # cookie только по https
    os.environ["TZ"] = "<+05>-5"  # сервер живёт по Гринвичу, а «сегодня» нужно казахстанское
    time.tzset()
Image.MAX_IMAGE_PIXELS = 60_000_000  # защита от картинок-«бомб»

NUTRITION = load_nutrition()
RULES = load_rules()
RECOGNIZER = Recognizer()
PRODUCT_RECOGNIZER = ProductRecognizer(RECOGNIZER.network)
MAX_PHOTOS = 8  # больше за раз обрабатывать долго
BAD_PHOTO = (OSError, ValueError, SyntaxError, Image.DecompressionBombError)
PRODUCTS = load_products()
RECIPES = load_recipes()
RECIPE_KEYS = {"recipe:" + item["id"]: item for item in RECIPES}  # так рецепт записан в дневнике


def secret_key():
    """Ключ для подписи cookie: создаётся один раз и не попадает в Git."""
    if ONLINE:
        return os.environ["SECRET_KEY"]  # без ключа сайт не запустится, и это правильно
    path = ROOT / "data" / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
        path.chmod(0o600)
    return path.read_text()


app.secret_key = secret_key()


# ---------- Общее для всех страниц ----------

@app.before_request
def prepare():
    """Перед каждой страницей: открыть базу, узнать человека, проверить форму."""
    if request.endpoint == "static":
        return
    if ONLINE:
        g.base = browser_store.open_base(request.cookies.get(browser_store.NAME), app.secret_key)
        g.stored = browser_store.pack(g.base, app.secret_key)
    else:
        g.base = database.connect(app.config.get("DATABASE"))
    g.user = database.find_user(g.base, "id", session.get("user_id"))
    # Секретный код в форме доказывает, что её отправил наш сайт, а не чужой
    if "code" not in session:
        session["code"] = secrets.token_hex(16)
    if request.method == "POST" and not secrets.compare_digest(
            request.form.get("code", ""), session["code"]):
        abort(400)


@app.after_request
def save_to_browser(response):
    """В интернете кладём изменённые анкету и дневник обратно в браузер человека."""
    if "stored" in g:
        text = browser_store.pack(g.base, app.secret_key)
        if text and text != g.stored:
            response.set_cookie(browser_store.NAME, text, max_age=browser_store.YEAR,
                                secure=True, httponly=True, samesite="Lax")
        elif not text and g.stored:
            response.delete_cookie(browser_store.NAME, secure=True, httponly=True, samesite="Lax")
    return response


@app.teardown_request
def close_base(error):
    if "base" in g:
        g.base.close()


@app.context_processor
def common_values():
    return {"online": ONLINE, "user": g.get("user"), "code": session.get("code"), "NUTRIENTS": NUTRIENTS, "VITAMINS": VITAMINS,
            "LIMITS": LIMITS, "anketa": anketa, "goals": count_goals(g.user["profile"]) if g.get("user") else {}}


@app.template_filter("number")
def number(value):
    """Число по-русски: 12,5. Нет данных — так и пишем."""
    if value is None:
        return "нет данных"
    return f"{value:.0f}" if value >= 100 or value == int(value) else f"{value:.1f}".replace(".", ",")


def login_needed(page):
    """Обёртка: без входа отправляет на страницу входа."""
    @functools.wraps(page)
    def wrapper(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"))
        return page(*args, **kwargs)
    return wrapper


# ---------- Регистрация, вход, анкета ----------

def read_profile_form():
    """Собирает ответы анкеты в обычный словарь."""
    form = request.form.to_dict()
    form["allergies"] = request.form.getlist("allergies")
    form["diseases"] = request.form.getlist("diseases")
    return form


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html", form={}, errors=[])
    form = read_profile_form()
    profile, errors = anketa.validate_profile(form)
    login_name = form.get("login", "").strip()
    password = form.get("password", "")
    if not 3 <= len(login_name) <= 30:
        errors.insert(0, "Логин — от 3 до 30 знаков.")
    if not 8 <= len(password) <= 200:
        errors.insert(0, "Пароль — не короче 8 знаков.")
    if not errors:
        # Сам пароль не храним, только хеш: из него пароль не восстановить
        user_id = database.add_user(g.base, login_name, generate_password_hash(password), profile)
        if user_id is not None:
            session["user_id"] = user_id
            return redirect(url_for("home"))
        errors.append("Такой логин уже занят, придумайте другой.")
    return render_template("register.html", form=form, errors=errors), 400


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = database.find_user(g.base, "login", request.form.get("login", "").strip())
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session["user_id"] = user["id"]
            return redirect(url_for("home"))
        error = "Неверный логин или пароль."
    return render_template("login.html", error=error), 400 if error else 200


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile", methods=["GET", "POST"])
@login_needed
def profile():
    if request.method == "GET":
        return render_template("profile.html", form=g.user["profile"], errors=[])
    form = read_profile_form()
    new_profile, errors = anketa.validate_profile(form)
    if errors:
        return render_template("profile.html", form=form, errors=errors), 400
    database.save_profile(g.base, g.user["id"], new_profile)
    flash("Анкета сохранена.")
    return redirect(url_for("profile"))


@app.post("/delete-me")
@login_needed
def delete_me():
    if not request.form.get("sure"):
        flash("Чтобы удалить данные, поставьте галочку подтверждения.")
        return redirect(url_for("profile"))
    database.delete_user(g.base, g.user["id"])
    session.clear()
    return redirect(url_for("login"))


# ---------- Фото блюда → КБЖУ ----------

def small_preview(file):
    """Уменьшенная копия фото прямо в странице: на диск ничего не пишем."""
    from core.features import open_photo
    file.seek(0)
    photo = open_photo(file)
    photo.thumbnail((640, 640))
    memory = io.BytesIO()
    photo.save(memory, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(memory.getvalue()).decode()


def dish_groups():
    """Список блюд для страницы, отдельно по кухням."""
    groups = {name: {} for name in KITCHENS.values()}
    for label, dish in NUTRITION.items():
        groups[KITCHENS[kitchen_of(label)]][label] = dish
    return groups


@app.route("/")
@login_needed
def home():
    today = datetime.date.today()
    total, _ = add_up([meal["portion"] for meal in read_meals(today)])
    return render_template("home.html", groups=dish_groups(), kitchens={**KITCHENS, "auto": "Не знаю"}, total=total,
                           streak=read_streak(today))


def add_portion(variant):
    """Добавляет к варианту ответа КБЖУ обычной порции: их видно сразу после фото."""
    chosen, profile = NUTRITION[variant["dish"]], g.user["profile"]
    portion = count_portion(chosen, chosen["portion"])
    percent = None
    if portion["kcal"] is not None:
        percent = round(portion["kcal"] / count_goals(profile)["kcal"] * 100)
    return {**variant, "grams": chosen["portion"], "portion": portion, "percent": percent,
            "warnings": find_pork(chosen, profile) + find_warnings(chosen["allergens"], portion, profile, RULES)}


@app.post("/photo")
@login_needed
def photo():
    file = request.files.get("photo")
    kitchen = request.form.get("kitchen", "auto")
    if kitchen != "auto" and kitchen not in KITCHENS:
        abort(400)
    if file is None or file.filename == "":
        flash("Сначала выберите фото.")
        return redirect(url_for("home"))
    try:
        if kitchen == "auto":
            kitchen = RECOGNIZER.guess_kitchen(file.stream)
            file.stream.seek(0)
        variants, sure, problem = RECOGNIZER.recognize(file.stream, kitchen)
        file.stream.seek(0)
        other = RECOGNIZER.recognize(file.stream, "world" if kitchen == "local" else "local")[0]
        preview = small_preview(file.stream)
    except BAD_PHOTO:
        flash("Файл не открылся как фото. Подойдут JPG, PNG или WEBP.")
        return redirect(url_for("home"))
    variants, other = [add_portion(item) for item in variants], [add_portion(item) for item in other]
    return render_template("choose.html", best=variants[0], variants=variants, sure=sure, problem=problem, preview=preview, other=other, groups=dish_groups())


@app.route("/dish/<label>")
@login_needed
def dish(label):
    if label not in NUTRITION:
        abort(404)
    chosen = NUTRITION[label]
    grams, error = check_grams(request.args.get("grams", chosen["portion"]))
    if error:
        flash(error)
        grams = chosen["portion"]
    portion = count_portion(chosen, grams)
    sizes = [(name, round(chosen["portion"] * share)) for name, share in SIZES.values()]
    kcal_range = None
    if portion["kcal"] is not None:
        kcal_range = (round(portion["kcal"] * (1 - RANGE)), round(portion["kcal"] * (1 + RANGE)))
    recipe = json.loads((ROOT / "data" / "dish_recipes.json").read_text(encoding="utf-8"))[label]
    return render_template("dish.html", dish=chosen, grams=grams, portion=portion, sizes=sizes,
                           kcal_range=kcal_range, recipe=recipe,
                           warnings=find_pork(chosen, g.user["profile"]) + find_warnings(
                               chosen["allergens"], portion, g.user["profile"], RULES))


# ---------- Рецепты по продуктам ----------

@app.route("/recipes")
@login_needed
def recipes():
    have = [name for name in request.args.getlist("have") if name in PRODUCTS]
    groups = {}
    for name, product in PRODUCTS.items():
        if name not in BASIC:
            groups.setdefault(product["group"], []).append(name)
    found, enough, excluded = [], True, 0
    if have:
        found, enough, excluded = choose_recipes(have, g.user["profile"], RECIPES, PRODUCTS, RULES)
    return render_template("recipes.html", have=have, groups=groups, found=found, enough=enough,
                           excluded=excluded, total=len(RECIPES), can_see=list(PRODUCT_CLASSES))


@app.post("/product-photos")
@login_needed
def product_photos():
    """Одно фото — один продукт. Человек подтверждает каждый ответ."""
    have = [name for name in request.form.getlist("have") if name in PRODUCTS]
    files = [file for file in request.files.getlist("photos") if file.filename]
    if not files:
        flash("Сначала выберите фото продуктов.")
        return redirect(url_for("recipes", have=have))
    if len(files) > MAX_PHOTOS:
        flash(f"За один раз можно {MAX_PHOTOS} фото. Остальные не обработаны.")
    seen, bad = [], []
    for file in files[:MAX_PHOTOS]:
        try:
            names = PRODUCT_RECOGNIZER.recognize(file.stream)
            seen.append({"names": names, "preview": small_preview(file.stream)})
        except BAD_PHOTO:
            bad.append(file.filename)
    if bad:
        flash("Не открылись как фото: " + ", ".join(bad))
    if not seen:
        return redirect(url_for("recipes", have=have))
    return render_template("products.html", seen=seen, have=have, can_see=list(PRODUCT_CLASSES))


@app.route("/recipe/<recipe_id>")
@login_needed
def recipe(recipe_id):
    for item in RECIPES:
        if item["id"] == recipe_id:
            break
    else:  # цикл дошёл до конца и ничего не нашёл
        abort(404)
    have = [name for name in request.args.getlist("have") if name in PRODUCTS]
    return render_template("recipe.html", recipe=item, have=have, BASIC=BASIC, weight=recipe_weight(item),
                           danger=check_recipe(item, g.user["profile"], PRODUCTS, RULES),
                           rating=rate_recipe(item, have, g.user["profile"], PRODUCTS),
                           portion=count_recipe(item, PRODUCTS))


# ---------- Дневник ----------

@app.route("/diary", methods=["GET", "POST"])
@login_needed
def diary():
    today = datetime.date.today()
    if request.method == "POST":
        label = request.form.get("dish")
        grams, error = check_grams(request.form.get("grams", ""))
        if (label not in NUTRITION and label not in RECIPE_KEYS) or error:
            flash(error or "Такого блюда нет.")
            return redirect(url_for("home"))
        database.add_meal(g.base, g.user["id"], today.isoformat(), label, grams)
        return redirect(url_for("diary"))

    try:
        day = datetime.date.fromisoformat(request.args.get("day", today.isoformat()))
    except ValueError:
        day = today
    week = [today - datetime.timedelta(days=shift) for shift in range(6, -1, -1)]
    chart = []
    for date in week:
        meals = read_meals(date)
        total, _ = add_up([meal["portion"] for meal in meals])
        chart.append({"date": date.isoformat(), "name": DAYS[date.weekday()],
                      "kcal": round(total["kcal"]), "count": len(meals)})
    top = max(max(bar["kcal"] for bar in chart), 1)
    meals = read_meals(day)
    total, unknown = add_up([meal["portion"] for meal in meals])
    return render_template("diary.html", day=day, today=today, meals=meals, total=total,
                           unknown=unknown, chart=chart, top=top, streak=read_streak(today),
                           done=is_day_done(total, count_goals(g.user["profile"])))


def read_meals(day):
    """Записи за день вместе с посчитанным КБЖУ."""
    rows = database.meals_between(g.base, g.user["id"], day.isoformat(), day.isoformat())
    return [{"id": row["id"], "grams": row["grams"], **count_food(row["dish"], row["grams"])} for row in rows]


def recipe_weight(item):
    """Вес сырых продуктов на одну порцию."""
    return round(sum(item["ingredients"].values()) / item["servings"])


def count_food(key, grams):
    """Название и состав записи дневника: это блюдо или рецепт."""
    if key in NUTRITION:
        return {"name": NUTRITION[key]["name"], "portion": count_portion(NUTRITION[key], grams)}
    item = RECIPE_KEYS[key]
    # Состав известен на порцию, поэтому пересчитываем его на 100 г
    per_100 = {name: None if value is None else value * 100 / recipe_weight(item)
               for name, value in count_recipe(item, PRODUCTS).items()}
    return {"name": item["name"], "portion": count_portion(per_100, grams)}


def read_streak(today):
    """Серия: складываем каждый день дневника и смотрим, где норма набрана."""
    days = {}
    for row in database.meals_between(g.base, g.user["id"], "", today.isoformat()):
        days.setdefault(row["day"], []).append(count_food(row["dish"], row["grams"])["portion"])
    goals = count_goals(g.user["profile"])
    done = {datetime.date.fromisoformat(day) for day, portions in days.items()
            if is_day_done(add_up(portions)[0], goals)}
    return count_streak(done, today)


@app.post("/diary/<int:meal_id>/delete")
@login_needed
def delete_meal(meal_id):
    database.delete_meal(g.base, g.user["id"], meal_id)
    return redirect(request.referrer if request.referrer and
                    request.referrer.startswith(request.host_url) else url_for("diary"))


# ---------- Как это работает и ошибки ----------

@app.route("/how")
def how():
    test = json.loads((REPORT / "test.json").read_text(encoding="utf-8"))
    world = json.loads((REPORT / "world_test.json").read_text(encoding="utf-8"))
    web = json.loads((REPORT / "web_photos.json").read_text(encoding="utf-8"))
    products = json.loads((REPORT / "products_test.json").read_text(encoding="utf-8"))
    web_products = json.loads((REPORT / "web_products.json").read_text(encoding="utf-8"))
    return render_template("how.html", test=test, world=world, web=web, products=products, web_products=web_products, rules=RULES, count=len(NUTRITION))


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(413)
@app.errorhandler(500)
def show_error(error):
    texts = {400: "Форма устарела. Вернитесь назад, обновите страницу и попробуйте ещё раз.",
             404: "Такой страницы нет.", 413: "Файл слишком большой: все фото вместе — до 60 МБ."}
    status = getattr(error, "code", 500)
    return render_template("error.html", text=texts.get(status, "Что-то сломалось у нас. Попробуйте ещё раз.")), status


if __name__ == "__main__":
    app.run(host="0.0.0.0" if "--phone" in sys.argv else "127.0.0.1", port=5050)
