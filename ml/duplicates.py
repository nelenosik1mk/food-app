"""Ищет почти одинаковые фото в разных частях датасета.

В CAFD есть кадры из видео. Если соседние кадры попали и в обучение,
и в тест, модель «узнаёт» знакомый кадр, и точность получается завышенной.
"""

import numpy as np


def highest_similarity(vectors, others):
    """Для каждого фото: сходство с самым похожим фото из others (0…1)."""
    # Длина векторов равна 1, поэтому произведение — это косинусное сходство
    return (vectors @ others.T).max(axis=1)


def remove_similar(part, others, limit):
    """Убирает из part фото, которые почти совпадают с фото из others."""
    keep = highest_similarity(part["vectors"], others["vectors"]) < limit
    cleaned = {name: values[keep] for name, values in part.items()}
    return cleaned, int(np.sum(~keep))
