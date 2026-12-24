"""Что отвечает модель на еду, которой нет в списке? Фото из других классов Food-101.

Запуск: .venv/bin/python -m ml.check_unknown
"""

import io
import json

import numpy as np
import pyarrow.parquet as pq

from core.dishes import DISHES
from core.recognizer import FAR, Recognizer
from ml.paths import FOOD101, REPORT
from ml.train import load_part

PER_CLASS = 3


def main():
    # Граница «далеко»: насколько близок сосед у проверочных фото знакомых блюд
    model, val = Recognizer(), load_part("val", "world")
    nearest = np.sqrt(np.maximum(0, 2 - 2 * (val["vectors"] @ model.models["world"]["vectors"].T).max(axis=1)))
    print("99 % проверочных фото ближе", round(float(np.percentile(nearest, 99)), 3), "сейчас FAR =", FAR)

    path = FOOD101 / "download" / "val-0.parquet"
    names = json.loads(pq.read_schema(path).metadata[b"huggingface"])["info"]["features"]["label"]["names"]
    known = {folder for dish in DISHES.values() for folder in dish["folders"]}
    taken, far, unsure = {}, {"local": 0, "world": 0}, {"local": 0, "world": 0}
    for batch in pq.ParquetFile(path).iter_batches(batch_size=200):
        for row in batch.to_pylist():
            name = names[row["label"]]
            if name in known or taken.get(name, 0) >= PER_CLASS:
                continue
            taken[name] = taken.get(name, 0) + 1
            for kitchen in far:
                _, sure, problem = model.recognize(io.BytesIO(row["image"]["bytes"]), kitchen)
                far[kitchen] += problem is not None and "нет блюда" in problem
                unsure[kitchen] += not sure
    total = sum(taken.values())
    result = {"фото незнакомой еды": total, "видов еды": len(taken), "написала «нет в списке»": far,
              "не уверена": unsure}
    (REPORT / "unknown.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
