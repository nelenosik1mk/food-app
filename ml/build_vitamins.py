"""Достаёт витамины и минералы продуктов из архива USDA SR Legacy.

Запуск: .venv/bin/python -m ml.build_vitamins
Архив (6 МБ, открытые данные): https://fdc.nal.usda.gov/download-datasets
Пишет data/vitamins.csv: сколько вещества в 100 г продукта
"""

import csv
import io
import zipfile

from core.nutrition import VITAMINS
from ml.paths import ROOT

ARCHIVE = ROOT / "data" / "usda" / "sr_legacy_csv_2018-04.zip"
# Номера веществ в таблице USDA nutrient.csv
CODES = {"1106": "vit_a", "1162": "vit_c", "1114": "vit_d", "1178": "vit_b12", "1190": "folate",
         "1087": "calcium", "1089": "iron", "1090": "magnesium", "1092": "potassium", "1095": "zinc"}


def main():
    data = ROOT / "data"
    foods = {}
    for name in ["ingredients.csv", "dish_ingredients.csv"]:
        with open(data / name, encoding="utf-8") as file:
            for row in csv.DictReader(file):
                foods[row["fdc_id"]] = {"name": row["name"], "fdc_id": row["fdc_id"]}

    with zipfile.ZipFile(ARCHIVE) as archive:
        path = [name for name in archive.namelist() if name.endswith("/food_nutrient.csv")][0]
        # Таблица большая (36 МБ), поэтому читаем по строке прямо из архива
        for row in csv.DictReader(io.TextIOWrapper(archive.open(path), "utf-8")):
            if row["fdc_id"] in foods and row["nutrient_id"] in CODES:
                foods[row["fdc_id"]][CODES[row["nutrient_id"]]] = float(row["amount"])

    with open(data / "vitamins.csv", "w", encoding="utf-8", newline="") as file:
        table = csv.DictWriter(file, ["name", "fdc_id", *VITAMINS])
        table.writeheader()
        table.writerows(foods.values())  # чего нет в USDA, останется пустым
    print("Продуктов:", len(foods))


if __name__ == "__main__":
    main()
