"""База данных SQLite: пользователи и дневник питания."""

import json
import sqlite3
from pathlib import Path

DATABASE = Path(__file__).parent.parent / "data" / "app.db"


def connect(path=None):
    """Открывает базу и создаёт таблицы, если их ещё нет."""
    base = sqlite3.connect(path or DATABASE)
    base.row_factory = sqlite3.Row  # к столбцам можно обращаться по имени
    base.execute("PRAGMA foreign_keys = ON")
    base.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, profile TEXT NOT NULL)""")
    base.execute("""CREATE TABLE IF NOT EXISTS diary (
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        day TEXT NOT NULL, dish TEXT NOT NULL, grams INTEGER NOT NULL)""")
    return base


# Знаки «?» вместо склейки строк защищают от SQL-инъекций

def add_user(base, login, password_hash, profile):
    """Добавляет человека. Если логин занят, возвращает None."""
    try:
        with base:
            cursor = base.execute("INSERT INTO users (login, password_hash, profile) VALUES (?, ?, ?)",
                                  (login, password_hash, json.dumps(profile, ensure_ascii=False)))
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None


def find_user(base, column, value):
    """Ищет человека по id или логину."""
    query = "SELECT * FROM users WHERE id = ?" if column == "id" else "SELECT * FROM users WHERE login = ?"
    row = base.execute(query, (value,)).fetchone()
    if row is None:
        return None
    user = dict(row)
    user["profile"] = json.loads(user["profile"])
    return user


def save_profile(base, user_id, profile):
    with base:
        base.execute("UPDATE users SET profile = ? WHERE id = ?",
                     (json.dumps(profile, ensure_ascii=False), user_id))


def delete_user(base, user_id):
    """Удаляет человека. Его дневник база удаляет сама (ON DELETE CASCADE)."""
    with base:
        base.execute("DELETE FROM users WHERE id = ?", (user_id,))


def add_meal(base, user_id, day, dish, grams):
    with base:
        base.execute("INSERT INTO diary (user_id, day, dish, grams) VALUES (?, ?, ?, ?)",
                     (user_id, day, dish, grams))


def delete_meal(base, user_id, meal_id):
    """user_id в условии не даёт удалить чужую запись."""
    with base:
        base.execute("DELETE FROM diary WHERE id = ? AND user_id = ?", (meal_id, user_id))


def meals_between(base, user_id, first_day, last_day):
    return base.execute("SELECT * FROM diary WHERE user_id = ? AND day BETWEEN ? AND ? ORDER BY id",
                        (user_id, first_day, last_day)).fetchall()
