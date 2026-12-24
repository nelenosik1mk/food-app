"""Фото продуктов → признаки. Запуск: .venv/bin/python -m ml.prepare_products"""

import numpy as np

from core.features import load_network, open_photo, photos_to_vectors
from core.product_classes import PRODUCT_CLASSES, SKIP
from ml.paths import FEATURES, GROCERY

BATCH = 64


def list_photos(part):
    """Список (путь, продукт) по готовому разделению авторов."""
    names = {folder: name for name, folders in PRODUCT_CLASSES.items() for folder in folders}
    photos = []
    for line in (GROCERY / f"{part}.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        path = line.split(",")[0].strip()
        folders = path.split("/")
        if folders[2] in names and not any(skip in folders for skip in SKIP):
            photos.append((path, names[folders[2]]))
    return photos


def main():
    network = load_network()
    for part in ["train", "val", "test"]:
        photos = list_photos(part)
        # Папки у авторов называются по-разному, поэтому проверяем, что никого не потеряли
        lost = set(PRODUCT_CLASSES) - {label for _, label in photos}
        if lost:
            print(f"В части {part} нет фото: {', '.join(sorted(lost))}")
        vectors = []
        for start in range(0, len(photos), BATCH):
            images = [open_photo(GROCERY / path) for path, _ in photos[start:start + BATCH]]
            vectors.append(photos_to_vectors(network, images))
        np.savez(FEATURES / f"products_{part}.npz", vectors=np.concatenate(vectors),
                 labels=np.array([label for _, label in photos]), paths=np.array([path for path, _ in photos]))
        print(part, len(photos), flush=True)


if __name__ == "__main__":
    main()
