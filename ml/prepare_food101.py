"""Достаёт из набора Food-101 фото нужных блюд и делит их на три части.

Запуск: .venv/bin/python -m ml.prepare_food101
Нужны файлы data/food101/download/*.parquet с Hugging Face (ethz/food101).
Берём часть validation: в ней авторы набора проверили названия вручную.
"""

import json
import random

import pyarrow.parquet as pq

from core.dishes import DISHES
from ml.paths import FOOD101

PARTS = {"train": 150, "val": 40, "test": 60}  # фото на блюдо, всего 250


def main():
    files = sorted((FOOD101 / "download").glob("*.parquet"))
    # Названия папок лежат в описании файла: номер класса → имя
    names = json.loads(pq.read_schema(files[0]).metadata[b"huggingface"])
    names = names["info"]["features"]["label"]["names"]
    wanted = {folder: len(dish["folders"]) for dish in DISHES.values() if dish.get("source") == "food101"
              for folder in dish["folders"]}

    photos = {folder: [] for folder in wanted}
    for path in files:
        for batch in pq.ParquetFile(path).iter_batches(batch_size=500):
            for row in batch.to_pylist():
                if names[row["label"]] in wanted:
                    photos[names[row["label"]]].append(row["image"]["bytes"])

    for folder, images in photos.items():
        random.Random(42).shuffle(images)  # 42 — чтобы деление всегда было одинаковым
        start = 0
        for part, count in PARTS.items():
            count //= wanted[folder]  # у блюда две папки — берём из каждой половину
            place = FOOD101 / part / folder
            place.mkdir(parents=True, exist_ok=True)
            for number, image in enumerate(images[start:start + count]):
                (place / f"{number:03}.jpg").write_bytes(image)
            start += count
        print(folder, len(images))


if __name__ == "__main__":
    main()
