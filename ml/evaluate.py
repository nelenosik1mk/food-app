"""Шаг 3. Честная оценка на тестовой части. Запускаем ОДИН раз.

Сначала выбираем цель X, потом смотрим результат:
.venv/bin/python -m ml.evaluate --goal X
"""

import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import confusion_matrix
from sklearn.neighbors import KNeighborsClassifier

from core.dishes import DISHES, KITCHENS, kitchen_of
from core.knn import knn_predict
from ml.paths import MODELS, PREFIX, REPORT
from ml.train import load_part

def draw_matrix(real, predicted, kitchen):
    """Матрица ошибок: строка — настоящее блюдо, столбец — ответ модели."""
    labels = [label for label in DISHES if kitchen_of(label) == kitchen]
    names = [DISHES[label]["name"] for label in labels]
    matrix = confusion_matrix(real, predicted, labels=labels)
    percents = matrix / matrix.sum(axis=1, keepdims=True) * 100
    figure, axes = plt.subplots(figsize=(17, 16))
    axes.imshow(percents, cmap="Greens", vmin=0, vmax=100)
    for row in range(len(labels)):
        for column in range(len(labels)):
            if matrix[row, column] > 0:
                color = "white" if percents[row, column] > 55 else "black"
                axes.text(column, row, matrix[row, column], ha="center", va="center",
                          fontsize=8, color=color)
    axes.set_xticks(range(len(names)), names, rotation=60, ha="right")
    axes.set_yticks(range(len(names)), names)
    axes.set_xlabel("Ответ модели")
    axes.set_ylabel("Настоящее блюдо")
    axes.set_title("Матрица ошибок на тестовой части (число фото)")
    figure.savefig(REPORT / f"{PREFIX[kitchen]}confusion_matrix.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--goal", type=float, required=True, help="цель X в процентах")
    parser.add_argument("--kitchen", choices=KITCHENS, default="local")
    options = parser.parse_args()
    goal, kitchen = options.goal, options.kitchen
    report = REPORT / f"{PREFIX[kitchen]}test.json"
    if report.exists():
        print(f"Тест уже проведён, результат в {report}. Повторно подгонять нельзя.")
        return

    model, test = np.load(MODELS[kitchen]), load_part("test", kitchen)
    vectors, labels, k = model["vectors"], model["labels"], int(model["k"])
    sklearn_model = KNeighborsClassifier(n_neighbors=k).fit(vectors, labels)
    shares = sklearn_model.predict_proba(test["vectors"])

    predicted, in_top3, sure, same, errors = [], [], [], [], []
    for number, photo in enumerate(test["vectors"]):
        answer = knn_predict(vectors, labels, photo, k)
        names = [name for name, _ in answer]
        real = test["labels"][number]
        predicted.append(names[0])
        in_top3.append(real in names)
        sure.append(answer[0][1] >= float(model["threshold"]))
        # Совпадение со scikit-learn: наш ответ набрал там наибольшую долю голосов
        position = list(sklearn_model.classes_).index(names[0])
        same.append(bool(np.isclose(shares[number][position], shares[number].max())))
        if names[0] != real:
            errors.append([str(test["paths"][number]), str(real), str(names[0]), round(answer[0][1], 2)])

    correct, sure = np.array(predicted) == test["labels"], np.array(sure)
    per_dish = {dish["name"]: round(correct[test["labels"] == label].mean() * 100, 1)
                for label, dish in DISHES.items() if kitchen_of(label) == kitchen}
    result = {"цель X, %": goal, "k": k, "фото в тесте": len(correct),
              "Top-1, %": round(correct.mean() * 100, 1), "Top-3, %": round(np.mean(in_top3) * 100, 1),
              "уверенные ответы, %": round(sure.mean() * 100, 1),
              "точность уверенных, %": round(correct[sure].mean() * 100, 1),
              "совпало со scikit-learn, %": round(np.mean(same) * 100, 1),
              "точность по блюдам, %": per_dish, "ошибки": errors}
    report.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    draw_matrix(test["labels"], predicted, kitchen)
    print({key: value for key, value in result.items() if key != "ошибки"})
    print("Гипотеза", "подтвердилась" if correct.mean() * 100 >= goal else "не подтвердилась")


if __name__ == "__main__":
    main()
