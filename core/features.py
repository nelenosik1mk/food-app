"""Превращает фото в список из 1280 чисел (признаки).

Используем готовую сеть MobileNetV2, обученную на ImageNet.
Мы её НЕ дообучаем: она только описывает фото числами, а решает наш KNN.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

try:
    import torch
    from torchvision import models
    WEIGHTS = models.MobileNet_V2_Weights.IMAGENET1K_V1
except ImportError:  # на хостинге PyTorch нет, там та же сеть считается на numpy
    torch = None
    from core.light_network import LightNetwork

MODELS_FOLDER = Path(__file__).parent.parent / "data" / "models"


def load_network():
    """Загружает сеть. Файл весов хранится в проекте, интернет не нужен."""
    if torch is None:
        return LightNetwork(MODELS_FOLDER / "mobilenet_light.npz")
    # Веса скачиваются только в первый раз, дальше берутся из папки
    state = WEIGHTS.get_state_dict(model_dir=str(MODELS_FOLDER), progress=False)
    network = models.mobilenet_v2(weights=None)
    network.load_state_dict(state)
    network.classifier = torch.nn.Identity()  # убираем слой с ответами ImageNet
    network.eval()
    return network


def open_photo(path):
    """Открывает фото, поворачивает как надо и делает цветным RGB."""
    with Image.open(path) as photo:
        return ImageOps.exif_transpose(photo).convert("RGB")


def photos_to_vectors(network, photos):
    """Переводит список фото в таблицу признаков (одна строка — одно фото)."""
    if torch is None:
        vectors = np.stack([network(photo) for photo in photos])
    else:
        prepare = WEIGHTS.transforms()  # размер 224×224 и нормировка цветов
        batch = torch.stack([prepare(photo) for photo in photos])
        with torch.no_grad():  # не обучаем, поэтому градиенты не нужны
            vectors = network(batch).numpy()
    # Делаем длину каждой строки равной 1: важен рисунок признаков, а не яркость
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / lengths
