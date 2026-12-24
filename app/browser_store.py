"""Для сайта в интернете: анкета и дневник хранятся в браузере самого человека.

Общей базы на сервере нет. На каждый запрос собираем маленькую базу в памяти
из подписанной cookie, а после ответа кладём изменения обратно. Поменять
данные чужой подписью нельзя, поэтому остальной код работает как обычно.
"""

from itsdangerous import BadSignature, URLSafeSerializer

from core import database

NAME = "food_data"
LIMIT = 3900  # браузер хранит в одной cookie около 4096 знаков
YEAR = 365 * 24 * 3600


def open_base(cookie, key):
    base = database.connect(":memory:")
    try:
        data = URLSafeSerializer(key, "food-data").loads(cookie or "")
    except BadSignature:
        return base  # cookie нет или её подделали: начинаем с пустой базы
    with base:
        base.executemany("INSERT INTO users VALUES (?, ?, ?, ?)", data["users"])
        base.executemany("INSERT INTO diary VALUES (?, ?, ?, ?, ?)", data["diary"])
    return base


def pack(base, key):
    """Собирает cookie. Если не помещается, забывает самые старые записи дневника."""
    users = []
    for user in base.execute("SELECT * FROM users"):
        users.append(list(user))
    diary = [list(meal) for meal in base.execute("SELECT id, user_id, day, dish, grams FROM diary ORDER BY day, id")]
    if not users:
        return ""
    while True:
        text = URLSafeSerializer(key, "food-data").dumps({"users": users, "diary": diary})
        if len(text) <= LIMIT or not diary:
            return text
        diary.pop(0)
