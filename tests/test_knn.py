"""Проверяем свой KNN на маленьких примерах и сравниваем со scikit-learn."""

import numpy as np
import pytest
from sklearn.neighbors import KNeighborsClassifier

from core.knn import choose_best_k, distance, find_neighbors, knn_predict, vote

POINTS = np.array([[0.0, 0.0], [0.0, 1.0], [5.0, 5.0], [5.0, 6.0], [9.0, 0.0]])
LABELS = np.array(["плов", "плов", "манты", "манты", "курт"])


def test_distance():
    # Треугольник 3-4-5
    assert distance(np.array([0.0, 0.0]), np.array([3.0, 4.0])) == 5.0


def test_near_point_gets_its_class():
    answer = knn_predict(POINTS, LABELS, np.array([0.1, 0.2]), k=2)
    assert answer[0] == ("плов", 1.0)


def test_three_different_variants():
    names = [name for name, _ in knn_predict(POINTS, LABELS, np.array([0.0, 0.0]), k=1)]
    assert len(names) == 3 and len(set(names)) == 3


def test_tie_goes_to_nearest():
    assert vote([(0.1, "манты"), (0.2, "плов")], 2)[0][0] == "манты"


@pytest.mark.parametrize("k", [0, -1, 6])
def test_wrong_k(k):
    with pytest.raises(ValueError):
        knn_predict(POINTS, LABELS, np.array([0.0, 0.0]), k=k)


def test_choose_best_k():
    # Рядом с новым «пловом» лежит одна ошибочная точка: k=1 ошибётся, k=3 нет
    train = np.array([[0.0], [0.3], [0.4], [9.0], [9.1], [9.2]])
    labels = np.array(["манты", "плов", "плов", "манты", "манты", "манты"])
    best_k, accuracy = choose_best_k(train, labels, np.array([[0.1]]), ["плов"], [1, 3])
    assert best_k == 3 and accuracy == {1: 0.0, 3: 1.0}


@pytest.mark.parametrize("k", [1, 3, 7])
def test_same_as_sklearn(k):
    generator = np.random.default_rng(0)
    train = generator.normal(size=(200, 10))
    labels = generator.integers(0, 4, size=200)
    model = KNeighborsClassifier(n_neighbors=k).fit(train, labels)
    for photo in generator.normal(size=(50, 10)):
        shares = model.predict_proba([photo])[0]
        name, confidence = knn_predict(train, labels, photo, k)[0]
        # При ничьей sklearn берёт меньший номер класса, а мы — ближайшего,
        # поэтому сравниваем долю голосов: наш ответ должен быть среди лучших
        assert confidence == pytest.approx(shares.max())
        assert shares[name] == pytest.approx(shares.max())
