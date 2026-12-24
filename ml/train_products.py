"""Второй KNN — для продуктов. Подбирает k на проверке, потом один раз тест.

Запуск: .venv/bin/python -m ml.train_products
"""

import json

import numpy as np

from core.knn import choose_best_k, find_neighbors, knn_predict, vote
from core.product_classes import PRODUCT_CLASSES
from ml.duplicates import remove_similar
from ml.paths import PRODUCTS_MODEL, REPORT
from ml.train import choose_threshold, load_part

K_VALUES = [1, 3, 5, 7, 9]
# Для блюд граница 0,90, а здесь 0,95: посмотрели пары глазами, ниже 0,95
# это разные прилавки, просто яблоки похожи на яблоки
SIMILAR_LIMIT = 0.95
RESULT = REPORT / "products_test.json"


def main():
    if RESULT.exists():
        print(f"Тест уже проведён: {RESULT}. Подгонять под него нельзя.")
        return
    train, val, test = (load_part(f"products_{part}") for part in ["train", "val", "test"])
    train, near_test = remove_similar(train, test, SIMILAR_LIMIT)
    train, near_val = remove_similar(train, val, SIMILAR_LIMIT)

    k, accuracy = choose_best_k(train["vectors"], train["labels"], val["vectors"], val["labels"], K_VALUES)
    shares, right = [], []
    for photo, label in zip(val["vectors"], val["labels"]):
        name, share = vote(find_neighbors(train["vectors"], train["labels"], photo), k)[0]
        shares.append(share)
        right.append(name == label)
    threshold = choose_threshold(np.array(shares), np.array(right))
    np.savez_compressed(PRODUCTS_MODEL, vectors=train["vectors"].astype("float32"),
                        labels=train["labels"], k=k, threshold=threshold)

    first, top3, errors = [], [], []
    for photo, real, path in zip(test["vectors"], test["labels"], test["paths"]):
        names = [name for name, _ in knn_predict(train["vectors"], train["labels"], photo, k)]
        first.append(names[0] == real)
        top3.append(real in names)
        if names[0] != real:
            errors.append([str(path), str(real), str(names[0])])
    first = np.array(first)
    result = {"k": k, "порог": round(threshold, 3), "продуктов": len(PRODUCT_CLASSES),
              "фото": {"обучение": len(train["labels"]), "проверка": len(val["labels"]), "тест": len(first)},
              "удалены похожие": near_test + near_val,
              "точность на проверке, %": {str(n): round(accuracy[n] * 100, 1) for n in K_VALUES},
              "Top-1, %": round(first.mean() * 100, 1), "Top-3, %": round(np.mean(top3) * 100, 1),
              "точность по продуктам, %": {name: round(first[test["labels"] == name].mean() * 100, 1)
                                           for name in PRODUCT_CLASSES}, "ошибки": errors}
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print({key: value for key, value in result.items() if key != "ошибки"})


if __name__ == "__main__":
    main()
