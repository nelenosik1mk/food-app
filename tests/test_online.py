"""Проверяем версию для интернета: сеть без PyTorch и данные в браузере."""

import numpy as np
import pytest
from PIL import Image

from app import browser_store
from app.main import RECOGNIZER, app
from core import database
from core.features import photos_to_vectors
from core.light_network import LightNetwork
from ml.paths import ROOT
from tests.test_site import FORM, picture, send

LIGHT = ROOT / "data" / "models" / "mobilenet_light.npz"
KEY = "test-key"


@pytest.mark.skipif(not LIGHT.exists(), reason="сначала запустите online.build")
@pytest.mark.parametrize("size", [(640, 480), (300, 501), (224, 224), (1281, 719)])
def test_light_network_same_as_pytorch(size):
    noise = np.random.default_rng(1).integers(0, 255, (9, 9, 3), dtype=np.uint8)
    photo = Image.fromarray(noise).resize(size, Image.BICUBIC)
    expected = photos_to_vectors(RECOGNIZER.network, [photo])[0]
    vector = LightNetwork(LIGHT)(photo)
    assert np.allclose(vector / np.linalg.norm(vector), expected, atol=1e-4)


def make_base(meals):
    base = database.connect(":memory:")
    user = database.add_user(base, "л" * 30, "x" * 162, {"liked": "курица", "allergies": ["milk"]})
    for number in range(meals):
        database.add_meal(base, user, f"2026-{number // 28 + 1:02}-{number % 28 + 1:02}", f"dish{number * 31 % 57}", number * 7919 % 2999 + 1)
    return base


def test_data_returns_from_cookie():
    base = browser_store.open_base(browser_store.pack(make_base(3), KEY), KEY)
    assert database.find_user(base, "login", "л" * 30)["profile"]["liked"] == "курица"
    assert len(database.meals_between(base, 1, "2026-01-01", "2026-12-31")) == 3


def test_foreign_cookie_is_rejected():
    text = browser_store.pack(make_base(1), "чужой ключ")
    for cookie in [text, text[:-3] + "abc", "", None]:
        assert database.find_user(browser_store.open_base(cookie, KEY), "id", 1) is None


def test_long_diary_forgets_oldest():
    text = browser_store.pack(make_base(330), KEY)
    meals = database.meals_between(browser_store.open_base(text, KEY), 1, "2026-01-01", "2026-12-31")
    assert len(text) <= browser_store.LIMIT and 28 < len(meals) < 330
    assert meals[-1]["grams"] == 329 * 7919 % 2999 + 1  # последняя запись на месте


def test_online_site_keeps_diary(monkeypatch):
    monkeypatch.setattr("app.main.ONLINE", True)
    first, second = app.test_client(), app.test_client()
    send(first, "/register", FORM)
    send(first, "/diary", {"dish": "manty", "grams": "250"})
    assert "Манты" in first.get("/diary").text
    assert second.get("/diary").status_code == 302  # чужой браузер ничего не видит
    send(first, "/logout")
    assert "Манты" not in first.get("/diary", follow_redirects=True).text
    send(first, "/login", {"login": FORM["login"], "password": FORM["password"]})
    assert "Манты" in first.get("/diary").text
    send(first, "/delete-me", {"sure": "1"})
    assert first.get_cookie(browser_store.NAME) is None
