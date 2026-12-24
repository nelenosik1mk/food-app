"""Рисует примеры самых уверенных ошибок для документации.

Запуск: .venv/bin/python -m ml.error_examples
"""

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from core.dishes import DISHES
from core.features import open_photo
from ml.paths import DATA, REPORT


def main():
    errors = json.loads((REPORT / "test.json").read_text(encoding="utf-8"))["ошибки"]
    errors.sort(key=lambda error: error[3], reverse=True)
    figure, axes = plt.subplots(2, 4, figsize=(14, 8))
    for place, (path, real, answer, share) in zip(axes.flat, errors):
        place.imshow(open_photo(DATA / path).resize((300, 300)))
        place.set_title(f"На самом деле: {DISHES[real]['name']}\n"
                        f"Ответ: {DISHES[answer]['name']} ({share * 100:.0f} %)", fontsize=8)
        place.axis("off")
    figure.savefig(REPORT / "error_examples.png", dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main()
