"""Дополнительная проверка на фото из интернета (НЕ на своих).

Берём только снимки из data/web_photos/chosen.txt: их отобрали глазами
ДО запуска модели (в кадре готовое блюдо, подпись верная).
Запуск: .venv/bin/python -m ml.check_web
"""

import json


from core.dishes import DISHES
from core.features import open_photo, photos_to_vectors
from core.recognizer import Recognizer
from ml.duplicates import highest_similarity
from ml.paths import REPORT
from ml.train import SIMILAR_LIMIT
from ml.web_photos import FOLDER


def main():
    model = Recognizer()
    names = (FOLDER / "chosen.txt").read_text(encoding="utf-8").split()
    first, top3, known, errors = 0, 0, [], []
    for name in names:
        photo = FOLDER / f"{name}.jpg"
        vector = photos_to_vectors(model.network, [open_photo(photo)])
        # Такое же фото могло попасть в обучение: CAFD тоже собран из интернета
        if highest_similarity(vector, model.models["local"]["vectors"])[0] >= SIMILAR_LIMIT:
            known.append(name)
            continue
        real = name.rsplit("_", 1)[0]
        answer = [variant["dish"] for variant in model.recognize(photo)[0]]
        first += answer[0] == real
        top3 += real in answer
        if answer[0] != real:
            errors.append([name, DISHES[real]["name"], DISHES[answer[0]]["name"]])
    total = len(names) - len(known)
    result = {"фото из интернета": total, "верно с первого раза": first, "верно среди трёх": top3,
              "Top-1, %": round(first / total * 100, 1), "Top-3, %": round(top3 / total * 100, 1),
              "пропущены, похожи на обучающие": known, "ошибки": errors}
    (REPORT / "web_photos.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
