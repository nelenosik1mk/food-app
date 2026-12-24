"""Вырезает обычную еду из фото UECFOOD-256 и делит на три части.

Запуск: .venv/bin/python -m ml.prepare_uecfood
Нужны папки data/uecfood/raw/<номер> из архива UECFOOD-256 (университет UEC, Япония).
Часть фото отобрана глазами ДО обучения, их номера в ml/uecfood_chosen.json:
в папке «oatmeal» половина снимков — печенье, а не каша, а на некоторых
фото из папок с курицей рядом лежит рис, и это уже «Рис с курицей»
"""

import json
import random
import shutil
from pathlib import Path

from PIL import Image

from core.dishes import DISHES
from ml.paths import DATA

FOLDER = DATA / "uecfood"
# Номера папок набора для каждого блюда
NUMBERS = {"rice": [1], "sausages": [38], "fried-fish": [45], "fried-chicken": [55, 80, 228, 229],
           "potatoes-meat": [59], "cutlets": [60], "fried-eggs": [68], "vegetable-salad": [87],
           "oatmeal": [155], "rice-chicken": [185]}
MAX_PHOTOS = 250  # как у блюд из Food-101, чтобы ни одно блюдо не перевешивало
SHARES = {"train": 0.6, "val": 0.16, "test": 0.24}
CHOSEN = {name: numbers.split() for name, numbers in
          json.loads((Path(__file__).parent / "uecfood_chosen.json").read_text()).items()}
EDGE = 0.1        # запас вокруг блюда


def cut_dishes(number):
    """На одном фото бывает несколько блюд, поэтому вырезаем нужное по разметке."""
    folder = FOLDER / "raw" / str(number)
    pictures, seen = [], set()
    for line in (folder / "bb_info.txt").read_text().splitlines()[1:]:
        name, *box = line.split()
        path = folder / f"{name}.jpg"
        if name in seen or not path.exists():
            continue  # второй кусок того же фото мог бы попасть и в обучение, и в тест
        if name in CHOSEN["rice-chicken"] or name not in CHOSEN.get(str(number), [name]):
            continue  # это другое блюдо
        seen.add(name)
        left, top, right, bottom = map(int, box)
        side, height = (right - left) * EDGE, (bottom - top) * EDGE
        photo = Image.open(path).convert("RGB")
        pictures.append(photo.crop((max(0, left - side), max(0, top - height),
                                    min(photo.width, right + side), min(photo.height, bottom + height))))
    return pictures


def main():
    for part in SHARES:
        shutil.rmtree(FOLDER / part, ignore_errors=True)
    for label, numbers in NUMBERS.items():
        pictures = [picture for number in numbers for picture in cut_dishes(number)]
        if label == "rice-chicken":
            for name in CHOSEN[label]:  # здесь нужны и курица, и рис, поэтому не режем
                path = next((FOLDER / "raw").glob(f"*/{name}.jpg"))
                pictures.append(Image.open(path).convert("RGB"))
        random.Random(42).shuffle(pictures)  # 42 — чтобы деление всегда было одинаковым
        pictures = pictures[:MAX_PHOTOS]
        start = 0
        for part, share in SHARES.items():
            place = FOLDER / part / label
            place.mkdir(parents=True)
            count = round(len(pictures) * share)
            for number, picture in enumerate(pictures[start:start + count]):
                picture.save(place / f"{number:03}.jpg", quality=92)
            start += count
        print(DISHES[label]["name"], len(pictures))


if __name__ == "__main__":
    main()
