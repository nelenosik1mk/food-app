"""Проверяем сайт целиком, как будто им пользуется человек."""

import io

import pytest
from PIL import Image

from app.main import app

FORM = {"login": "tester", "password": "test-only-123", "age_group": "14-17", "spicy": "no",
        "cook_time": "30", "allergies": ["gluten"], "health_consent": "1"}


@pytest.fixture
def site(tmp_path):
    """Чистая база для каждого теста: настоящую не трогаем."""
    app.config["DATABASE"] = tmp_path / "test.db"
    yield app.test_client()
    app.config["DATABASE"] = None


def send(site, address, data=None):
    site.get("/login")
    with site.session_transaction() as session:
        code = session["code"]
    return site.post(address, data={**(data or {}), "code": code}, follow_redirects=True)


def picture(color="white"):
    memory = io.BytesIO()
    Image.new("RGB", (300, 200), color).save(memory, "JPEG")
    memory.seek(0)
    return memory


def test_register_photo_diary_delete(site):
    assert "Что на тарелке" in send(site, "/register", FORM).text
    page = send(site, "/photo", {"photo": (picture(), "photo.jpg")}).text
    assert page.count("% голосов") == 3
    page = site.get("/dish/manty?grams=200").text
    assert "аллерген: глютен" in page
    assert "Манты" in send(site, "/diary", {"dish": "manty", "grams": "200"}).text
    assert "Записей нет" in send(site, "/diary/1/delete").text
    send(site, "/delete-me", {"sure": "1"})
    assert "Неверный логин" in send(site, "/login", FORM).text


def test_password_is_hashed(site):
    send(site, "/register", FORM)
    assert FORM["password"].encode() not in app.config["DATABASE"].read_bytes()


def test_same_login_twice(site):
    send(site, "/register", FORM)
    send(site, "/logout")
    assert "уже занят" in send(site, "/register", FORM).text


def test_pages_need_login(site):
    for address in ["/", "/diary", "/profile", "/dish/plov"]:
        assert site.get(address).status_code == 302


def test_not_a_photo(site):
    send(site, "/register", FORM)
    assert "не открылся" in send(site, "/photo", {"photo": (io.BytesIO(b"text"), "a.jpg")}).text
    cut = io.BytesIO(picture().getvalue()[:400])
    assert "не открылся" in send(site, "/photo", {"photo": (cut, "a.jpg")}).text
    assert "Сначала выберите" in send(site, "/photo").text


def test_bad_grams_on_site(site):
    send(site, "/register", FORM)
    assert "Вес — от 1" in site.get("/dish/plov?grams=-5").text
    assert "Вес — от 1" in send(site, "/diary", {"dish": "plov", "grams": "0"}).text


def test_form_without_code_is_refused(site):
    assert site.post("/login", data={"login": "a", "password": "b"}).status_code == 400


def test_other_person_cannot_delete_my_meal(site):
    send(site, "/register", FORM)
    send(site, "/diary", {"dish": "plov", "grams": "100"})
    send(site, "/logout")
    send(site, "/register", {**FORM, "login": "second"})
    send(site, "/diary/1/delete")
    send(site, "/logout")
    send(site, "/login", FORM)
    assert "Плов" in site.get("/diary").text


def test_text_is_not_html(site):
    page = send(site, "/register", {**FORM, "login": "x", "liked": "<script>bad</script>"}).text
    assert "<script>bad" not in page


def test_public_pages(site):
    assert "77,9" in site.get("/how").text
    assert site.get("/nothing").status_code == 404


def test_recipes_pages(site):
    send(site, "/register", FORM)  # в анкете аллергия на глютен
    assert "Что есть дома" in site.get("/recipes").text
    page = site.get("/recipes?have=гречка&have=лук&have=морковь&have=чужое").text
    assert "Гречка с курицей" in page and "Почему вам" in page and "чужое" not in page
    assert "не подходит" in site.get("/recipe/pasta-tomato").text
    assert "не подходит" not in site.get("/recipe/grechka-chicken").text
    assert site.get("/recipe/nothing").status_code == 404


def test_product_photos(site):
    send(site, "/register", FORM)
    page = send(site, "/product-photos", {"have": "рис", "photos": [(picture("red"), "1.jpg"), (io.BytesIO(b"x"), "2.jpg")]}).text
    assert page.count('type="checkbox"') == 3 and "Не открылись как фото: 2.jpg" in page
    assert '<input type="hidden" name="have" value="рис">' in page
    assert "Сначала выберите" in send(site, "/product-photos").text
    many = {"photos": [(picture(), f"{number}.jpg") for number in range(9)]}
    page = send(site, "/product-photos", many).text
    assert page.count("<fieldset") == 8 and "Остальные не обработаны" in page


def test_dark_photo_and_not_food(site):
    send(site, "/register", FORM)
    assert "слишком тёмное" in send(site, "/photo", {"photo": (picture("black"), "a.jpg")}).text
    page = send(site, "/photo", {"photo": (picture("white"), "a.jpg")}).text
    assert "нет блюда из нашего списка" in page and "Не уверен" in page


def test_empty_form(site):
    page = send(site, "/register", {}).text
    assert "Проверьте ответы" in page and "Логин" in page


def test_world_kitchen(site):
    send(site, "/register", FORM)
    page = send(site, "/photo", {"photo": (picture(), "a.jpg"), "kitchen": "world"}).text
    assert page.count("% голосов") == 3 and "Если это другая кухня" in page
    assert send(site, "/photo", {"photo": (picture(), "a.jpg"), "kitchen": "mars"}).status_code == 400


def test_halal_warning(site):
    send(site, "/register", {**FORM, "halal": "1"})
    assert "со свининой" in site.get("/dish/carbonara").text
    assert "со свининой" not in site.get("/dish/plov").text


def test_diary_goals_and_recipe(site):
    send(site, "/register", FORM)
    page = site.get("/diary").text
    assert "Витамин C" in page and "из 2325 ккал" in page  # шкалы видны и в пустом дневнике
    page = send(site, "/diary", {"dish": "recipe:grechka-chicken", "grams": "294"}).text
    assert "Гречка с курицей" in page
    assert "Такого блюда нет" in send(site, "/diary", {"dish": "recipe:no", "grams": "100"}).text
    assert "Сегодня" in site.get("/").text


def test_streak_on_page(site):
    send(site, "/register", FORM)
    for dish in ["manty", "greek-salad", "omelette", "plov"]:
        send(site, "/diary", {"dish": dish, "grams": "700"})
    assert "Сегодня уже засчитано" in site.get("/diary").text


def test_photo_shows_nutrition_at_once(site, monkeypatch):
    # Ответ модели подменяем: здесь проверяем страницу, а не точность
    answer = [{"dish": label, "name": label, "share": 33} for label in ["rice-chicken", "plov", "kymyz"]]
    monkeypatch.setattr("app.main.RECOGNIZER.recognize", lambda file, kitchen: (answer, True, None))
    send(site, "/register", FORM)
    for kitchen in ["auto", "local", "world"]:
        page = send(site, "/photo", {"photo": (picture(), "a.jpg"), "kitchen": kitchen}).text
        assert "512" in page and "в порции" in page and "Белки" in page and "Углеводы" in page
    assert "Рис с курицей" in site.get("/dish/rice-chicken").text
