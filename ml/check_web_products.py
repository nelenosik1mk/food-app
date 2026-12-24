"""Проверка второй модели на фото с FoodiesFeed (НЕ на своих).

Снимки отобраны глазами до запуска модели. Картинки с пометкой «ИИ» не брали.
Запуск: .venv/bin/python -m ml.check_web_products
"""

import csv
import json

from core.features import load_network
from core.recognizer import ProductRecognizer
from ml.paths import REPORT, ROOT

FOLDER = ROOT / "data" / "web_products"


def main():
    model = ProductRecognizer(load_network())
    with open(FOLDER / "sources.csv", encoding="utf-8") as file:
        photos = list(csv.DictReader(file))
    first, top3, errors = 0, 0, []
    for photo in photos:
        names = model.recognize(FOLDER / photo["файл"])
        first += names[0] == photo["продукт"]
        top3 += photo["продукт"] in names
        if names[0] != photo["продукт"]:
            errors.append([photo["файл"], photo["продукт"], names])
    result = {"фото": len(photos), "верно с первого раза": first, "верно среди трёх": top3, "ошибки": errors}
    (REPORT / "web_products.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
