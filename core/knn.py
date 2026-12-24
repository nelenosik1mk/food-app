"""Свой алгоритм KNN (k ближайших соседей).

Идея: новое фото похоже на те фото, чьи числа-признаки ближе всего.
Находим k самых близких фото с известными ответами и голосуем.
"""

import numpy as np


def distance(first, second):
    """Евклидово расстояние: корень из суммы квадратов разностей."""
    difference = first - second
    return np.sqrt(np.dot(difference, difference))


def find_neighbors(train_vectors, train_labels, photo):
    """Возвращает список (расстояние, класс), от ближнего к дальнему."""
    neighbors = []
    # for, а не while: число фото в обучающей части известно заранее
    for number in range(len(train_vectors)):
        neighbors.append((distance(train_vectors[number], photo), train_labels[number]))
    # Сортируем только по расстоянию (это элемент с номером 0)
    neighbors.sort(key=lambda pair: pair[0])
    return neighbors


def vote(neighbors, k):
    """Голосование k ближайших. Возвращает список (класс, доля голосов)."""
    votes = {}
    for _, label in neighbors[:k]:
        votes[label] = votes.get(label, 0) + 1
    # При равенстве голосов выше тот, кто встретился раньше, то есть ближе:
    # словарь помнит порядок добавления, а sorted его не нарушает
    ranking = sorted(votes.items(), key=lambda pair: pair[1], reverse=True)
    return [(label, count / k) for label, count in ranking]


def knn_predict(train_vectors, train_labels, photo, k, variants=3):
    """Главная функция: список из нескольких (класс, уверенность)."""
    if k < 1 or k > len(train_vectors):
        raise ValueError("k должно быть от 1 до числа обучающих фото")
    neighbors = find_neighbors(train_vectors, train_labels, photo)
    answer = vote(neighbors, k)
    # Если среди k соседей меньше трёх разных блюд, добираем варианты
    # из следующих соседей. Голосов у них нет, поэтому уверенность 0
    known = [label for label, _ in answer]
    for _, label in neighbors[k:]:
        if len(answer) >= variants:
            break
        if label not in known:
            answer.append((label, 0.0))
            known.append(label)
    return answer[:variants]


def choose_best_k(train_vectors, train_labels, val_vectors, val_labels, k_values):
    """Подбирает k на ПРОВЕРОЧНОЙ части. Возвращает (лучшее k, точности)."""
    correct = {k: 0 for k in k_values}
    for number in range(len(val_vectors)):
        # Соседей ищем один раз на фото, а голосуем для каждого k
        neighbors = find_neighbors(train_vectors, train_labels, val_vectors[number])
        for k in k_values:
            if vote(neighbors, k)[0][0] == val_labels[number]:
                correct[k] += 1

    accuracy = {k: correct[k] / len(val_vectors) for k in k_values}
    best_k = k_values[0]
    for k in k_values:
        if accuracy[k] > accuracy[best_k]:
            best_k = k
    return best_k, accuracy
