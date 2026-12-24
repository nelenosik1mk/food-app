"""Рисует схемы для документации. Запуск: .venv/bin/python -m docs.make_figures"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ml.paths import ROOT

IMAGES = ROOT / "docs" / "images"


def draw_knn():
    """Учебный пример на плоскости: придуманные точки, k = 5."""
    random = np.random.default_rng(4)
    plov, manty = random.normal([2, 2], 0.75, (12, 2)), random.normal([4.6, 4], 0.75, (12, 2))
    photo = np.array([3.5, 3.1])
    points = np.vstack([plov, manty])
    order = np.argsort(np.linalg.norm(points - photo, axis=1))[:5]
    figure, axes = plt.subplots(figsize=(7, 4.6))
    for number in order:
        axes.plot(*zip(photo, points[number]), color="#888", linewidth=1.2, zorder=1)
    axes.scatter(*plov.T, s=70, color="#FBBF24", label="плов")
    axes.scatter(*manty.T, s=70, color="#C2410C", marker="s", label="манты")
    axes.scatter(*photo, s=230, color="#3B1F12", marker="*", label="новое фото", zorder=3)
    votes = int(sum(order < 12))
    axes.set_title(f"k = 5: за плов {votes}, за манты {5 - votes}")
    axes.set_xlabel("признак 1")
    axes.set_ylabel("признак 2")
    axes.legend()
    axes.grid(alpha=0.25)
    figure.savefig(IMAGES / "knn.png", dpi=200, bbox_inches="tight")


def draw_blocks():
    """Блок-схема: от фото до ответа."""
    figure, axes = plt.subplots(figsize=(10, 5.6))
    axes.set(xlim=(0, 10), ylim=(0, 5.6))
    axes.axis("off")
    boxes = {
        "photo": (0.1, 4.2, "Ввод:\nфото блюда"), "check": (2.65, 4.2, "Проверка файла,\nяркости"),
        "net": (5.2, 4.2, "MobileNetV2:\n1280 чисел"), "knn": (7.75, 4.2, "Наш KNN:\n3 варианта"),
        "confirm": (7.75, 2.3, "Человек выбирает\nблюдо и порцию"), "count": (5.2, 2.3, "Расчёт КБЖУ"),
        "safe": (2.65, 2.3, "Проверка\nпо анкете"), "out": (0.1, 2.3, "Вывод: КБЖУ,\nпредупреждения"),
        "food": (0.1, 0.4, "Ввод: продукты,\nфото или список"), "filter": (2.65, 0.4, "Фильтр\nбезопасности"),
        "rate": (5.2, 0.4, "Оценка\nрецептов"), "best": (7.75, 0.4, "Вывод: до 5\nрецептов"),
    }
    for x, y, text in boxes.values():
        color = "#FFF9F0" if text.startswith("Ввод") else "#FFE4CC"
        axes.add_patch(plt.Rectangle((x, y), 2.1, 1.1, facecolor=color, edgecolor="#C2410C", linewidth=1.5))
        axes.text(x + 1.05, y + 0.55, text, ha="center", va="center", fontsize=11)
    pairs = [("photo", "check"), ("check", "net"), ("net", "knn"), ("knn", "confirm"), ("confirm", "count"),
             ("count", "safe"), ("safe", "out"), ("food", "filter"), ("filter", "rate"), ("rate", "best")]
    for start, end in pairs:
        (x1, y1, _), (x2, y2, _) = boxes[start], boxes[end]
        if y1 != y2:
            ends = (x1 + 1.05, y1), (x2 + 1.05, y2 + 1.1)
        elif x2 > x1:
            ends = (x1 + 2.1, y1 + 0.55), (x2, y2 + 0.55)
        else:
            ends = (x1, y1 + 0.55), (x2 + 2.1, y2 + 0.55)
        axes.annotate("", xy=ends[1], xytext=ends[0], arrowprops={"arrowstyle": "->", "linewidth": 1.6})
    figure.savefig(IMAGES / "blocks.png", dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    IMAGES.mkdir(exist_ok=True)
    draw_knn()
    draw_blocks()
