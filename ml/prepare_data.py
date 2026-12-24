"""Шаг 1. Фото выбранных блюд → признаки → data/features/*.npz

Запуск: .venv/bin/python -m ml.prepare_data
"""

import hashlib

import numpy as np

from core.dishes import DISHES
from core.features import load_network, open_photo, photos_to_vectors
from ml.paths import DATA, FEATURES

BATCH = 64


def list_photos(part):
    """Собирает список (путь, класс) для части train, val или test."""
    photos = []
    for label, dish in DISHES.items():
        for folder in dish["folders"]:
            for path in sorted((DATA / dish.get("source", "cafd") / part / folder).glob("*.jpg")):
                photos.append((path, label))
    return photos


def main():
    FEATURES.mkdir(parents=True, exist_ok=True)
    network = load_network()
    for part in ["train", "val", "test"]:
        photos = list_photos(part)
        vectors, labels, paths, hashes, broken = [], [], [], [], []
        for start in range(0, len(photos), BATCH):
            images = []
            for path, label in photos[start:start + BATCH]:
                try:
                    images.append(open_photo(path))
                except OSError:
                    broken.append(str(path))  # повреждённый файл пропускаем
                    continue
                labels.append(label)
                paths.append(str(path.relative_to(DATA)))
                hashes.append(hashlib.md5(path.read_bytes()).hexdigest())
            if images:
                vectors.append(photos_to_vectors(network, images))
        np.savez(FEATURES / f"{part}.npz", vectors=np.concatenate(vectors),
                 labels=np.array(labels), paths=np.array(paths), hashes=np.array(hashes))
        print(f"{part}: {len(labels)} фото, повреждённых: {len(broken)}", flush=True)


if __name__ == "__main__":
    main()
