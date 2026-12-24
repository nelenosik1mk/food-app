"""Шаг 2. Подбор k и порога уверенности на проверочной части.

Запуск: .venv/bin/python -m ml.train (местные блюда)
или .venv/bin/python -m ml.train --kitchen world (мировые)
Тестовую часть здесь НЕ оцениваем: по ней только удаляем похожие кадры.
"""

import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.dishes import KITCHENS, kitchen_of
from core.knn import choose_best_k, find_neighbors, vote
from ml.duplicates import remove_similar
from ml.paths import FEATURES, MODELS, PREFIX, REPORT

K_VALUES = [1, 3, 5, 7, 9, 11, 15]
SIMILAR_LIMIT = 0.90      # выше — почти всегда один и тот же снимок (проверили глазами)
WANTED_ACCURACY = 0.90    # уверенные ответы должны быть верны в 90 % случаев


def load_part(name, kitchen="local"):
    """Читает признаки одной части датасета и оставляет блюда одной кухни."""
    with np.load(FEATURES / f"{name}.npz") as file:
        part = {key: file[key] for key in file.files}
    keep = np.array([kitchen_of(label) == kitchen for label in part["labels"]])
    return {key: values[keep] for key, values in part.items()}


def load_clean_parts(kitchen):
    """Убирает кадры-двойники. Тест не меняем, чистим остальные части."""
    train, val, test = (load_part(name, kitchen) for name in ["train", "val", "test"])
    val, val_removed = remove_similar(val, test, SIMILAR_LIMIT)
    train, near_test = remove_similar(train, test, SIMILAR_LIMIT)
    train, near_val = remove_similar(train, val, SIMILAR_LIMIT)
    removed = {"из проверки": val_removed, "из обучения": near_test + near_val}
    return train, val, test, removed


def choose_threshold(confidences, correct):
    """Наименьший порог, при котором уверенные ответы верны в 90 % случаев."""
    for threshold in sorted(set(confidences)):
        sure = confidences >= threshold
        if correct[sure].mean() >= WANTED_ACCURACY:
            return float(threshold)
    return 1.0


def draw_k_chart(accuracy, best_k, prefix):
    """График «точность при разных k»."""
    figure, axes = plt.subplots(figsize=(8, 4.5))
    values = [accuracy[k] * 100 for k in K_VALUES]
    axes.plot(K_VALUES, values, marker="o", color="#2E7D5B")
    axes.plot(best_k, accuracy[best_k] * 100, marker="o", markersize=12, color="#C8553D")
    for k, value in zip(K_VALUES, values):
        axes.annotate(f"{value:.1f}", (k, value), xytext=(0, 10),
                      textcoords="offset points", ha="center")
    axes.set_xticks(K_VALUES)
    axes.margins(y=0.25)
    axes.set_xlabel("k — число соседей")
    axes.set_ylabel("Точность на проверочной части, %")
    axes.set_title(f"Подбор k: лучшее значение k = {best_k}")
    axes.grid(alpha=0.3)
    figure.savefig(REPORT / f"{prefix}k_accuracy.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kitchen", choices=KITCHENS, default="local")
    kitchen = parser.parse_args().kitchen
    REPORT.mkdir(parents=True, exist_ok=True)
    train, val, test, removed = load_clean_parts(kitchen)
    print(f"Обучение {len(train['labels'])}, проверка {len(val['labels'])}, "
          f"тест {len(test['labels'])}. Удалены двойники: {removed}")

    best_k, accuracy = choose_best_k(train["vectors"], train["labels"],
                                     val["vectors"], val["labels"], K_VALUES)
    for k in K_VALUES:
        print(f"k = {k:2}: {accuracy[k] * 100:.1f} %")
    draw_k_chart(accuracy, best_k, PREFIX[kitchen])

    confidences, correct = [], []
    for photo, label in zip(val["vectors"], val["labels"]):
        name, share = vote(find_neighbors(train["vectors"], train["labels"], photo), best_k)[0]
        confidences.append(share)
        correct.append(name == label)
    confidences, correct = np.array(confidences), np.array(correct)
    threshold = choose_threshold(confidences, correct)
    sure = confidences >= threshold
    print(f"Лучшее k = {best_k}, порог = {threshold:.2f}: "
          f"уверенных ответов {sure.mean() * 100:.0f} %, из них верны {correct[sure].mean() * 100:.1f} %")

    np.savez_compressed(MODELS[kitchen], vectors=train["vectors"].astype("float32"),
                        labels=train["labels"], k=best_k, threshold=threshold)
    result = {"фото": {"обучение": len(train["labels"]), "проверка": len(val["labels"]),
                       "тест": len(test["labels"])},
              "удалены двойники": removed, "лучшее k": best_k, "порог": round(threshold, 3),
              "точность на проверке, %": {str(k): round(accuracy[k] * 100, 1) for k in K_VALUES},
              "уверенные ответы на проверке, %": round(sure.mean() * 100, 1),
              "точность уверенных ответов, %": round(correct[sure].mean() * 100, 1)}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    (REPORT / f"{PREFIX[kitchen]}validation.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
