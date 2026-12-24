"""Проверка на своих фото: папки data/own_photos/<название блюда>/

Запуск: .venv/bin/python -m ml.own_photos
"""

import json

import numpy as np

from core.dishes import DISHES
from core.features import load_network, open_photo, photos_to_vectors
from core.knn import knn_predict
from ml.paths import MODEL, REPORT, ROOT

FOLDER = ROOT / "data" / "own_photos"


def main():
    model, network = np.load(MODEL), load_network()
    vectors, labels, k = model["vectors"], model["labels"], int(model["k"])
    first, top3, errors, unread = 0, 0, [], []
    total = 0
    for label, dish in DISHES.items():
        for path in sorted((FOLDER / dish["name"]).glob("[!.]*")):
            try:
                photo = open_photo(path)
            except OSError:
                unread.append(path.name)  # например, HEIC с айфона
                continue
            answer = [name for name, _ in knn_predict(
                vectors, labels, photos_to_vectors(network, [photo])[0], k)]
            total += 1
            first += answer[0] == label
            top3 += label in answer
            if answer[0] != label:
                errors.append([path.name, dish["name"], DISHES[answer[0]]["name"]])
    if unread:
        print("Не открылись:", unread)
    if total == 0:
        print(f"Фото пока нет. Положите их в {FOLDER}")
        return
    result = {"своих фото": total, "Top-1, %": round(first / total * 100, 1),
              "Top-3, %": round(top3 / total * 100, 1), "ошибки": errors}
    (REPORT / "own_photos.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
