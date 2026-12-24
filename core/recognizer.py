"""Узнаёт блюдо на фото: сеть даёт признаки, наш KNN даёт ответ."""

import numpy as np
from PIL import ImageStat

from core.dishes import DISHES
from core.features import load_network, open_photo, photos_to_vectors
from core.knn import knn_predict
from ml.paths import MODELS, PRODUCTS_MODEL

# У 99 % проверочных фото блюд самое похожее обучающее фото ближе 0,82.
# Если дальше, то на фото, скорее всего, не блюдо из нашего списка
FAR = 0.82
CLOSEST = 5  # по стольким соседям решаем, какая это кухня (проверили на проверочной части)
DARK = 30  # средняя яркость от 0 до 255; при такой темноте точность падает


class Recognizer:
    """Один раз загружает обе модели (по одной на кухню) и хранит в памяти."""

    def __init__(self):
        self.models = {}
        for kitchen, path in MODELS.items():
            with np.load(path) as model:
                self.models[kitchen] = {"vectors": model["vectors"], "labels": model["labels"],
                                        "k": int(model["k"]), "threshold": float(model["threshold"])}
        self.network = load_network()

    def guess_kitchen(self, file):
        """Кухня, чьи обучающие фото в среднем ближе к новому фото."""
        vector = photos_to_vectors(self.network, [open_photo(file)])[0]
        means = {}
        for kitchen, model in self.models.items():
            distances = np.linalg.norm(model["vectors"] - vector, axis=1)
            means[kitchen] = np.sort(distances)[:CLOSEST].mean()
        return min(means, key=means.get)

    def recognize(self, file, kitchen="local"):
        """Возвращает (3 варианта, уверена ли модель, предупреждение или None)."""
        model = self.models[kitchen]
        photo = open_photo(file)
        vector = photos_to_vectors(self.network, [photo])[0]
        answer = knn_predict(model["vectors"], model["labels"], vector, model["k"])
        variants = [{"dish": label, "name": DISHES[label]["name"], "share": round(share * 100)}
                    for label, share in answer]
        nearest = np.linalg.norm(model["vectors"] - vector, axis=1).min()
        sure = answer[0][1] >= model["threshold"]

        if ImageStat.Stat(photo.convert("L")).mean[0] < DARK:
            return variants, False, "Фото слишком тёмное. Снимите ещё раз при хорошем свете."
        elif nearest > FAR:
            return variants, False, "Похоже, здесь нет блюда из нашего списка."
        else:
            return variants, sure, None


class ProductRecognizer:
    """То же для продуктов: сеть общая, а обучающие фото и k свои."""

    def __init__(self, network):
        with np.load(PRODUCTS_MODEL) as model:
            self.vectors, self.labels, self.k = model["vectors"], model["labels"], int(model["k"])
        self.network = network

    def recognize(self, file):
        """Возвращает 3 названия, от самого похожего."""
        vector = photos_to_vectors(self.network, [open_photo(file)])[0]
        return [str(name) for name, _ in knn_predict(self.vectors, self.labels, vector, self.k)]
