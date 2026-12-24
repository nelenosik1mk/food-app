"""MobileNetV2 на одном numpy: для сайта в интернете, куда PyTorch не помещается.

Веса те же самые, их готовит online/build.py. Ответы совпадают с PyTorch
(проверяет tests/test_online.py).
"""

import numpy as np
from PIL import Image

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
SPREAD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def prepare(photo):
    """Как в torchvision: короткая сторона 256, середина 224×224, нормировка цветов."""
    width, height = photo.size
    short = min(width, height)
    photo = photo.resize((int(256 * width / short), int(256 * height / short)), Image.BILINEAR)
    left, top = round((photo.width - 224) / 2), round((photo.height - 224) / 2)
    pixels = np.asarray(photo.crop((left, top, left + 224, top + 224)), dtype=np.float32) / 255
    return ((pixels - MEAN) / SPREAD).transpose(2, 0, 1)


def convolve(image, weights, stride, depthwise):
    """Свёртка: каждая точка ответа — сумма соседних точек, умноженных на веса."""
    size = weights.shape[2]
    if size == 1:  # соседей нет, это обычное умножение матриц
        flat = weights[:, :, 0, 0] @ image.reshape(len(image), -1)
        return flat.reshape(-1, *image.shape[1:])
    padded = np.pad(image, ((0, 0), (1, 1), (1, 1)))
    result = 0
    for row in range(size):
        for column in range(size):
            shifted = padded[:, row:row + image.shape[1]:stride, column:column + image.shape[2]:stride]
            if depthwise:  # каждый слой картинки считается отдельно
                result = result + weights[:, 0, row, column][:, None, None] * shifted
            else:
                result = result + np.tensordot(weights[:, :, row, column], shifted, 1)
    return result


class LightNetwork:
    def __init__(self, path):
        with np.load(path) as file:
            self.plan = file["plan"]  # строка: шаг, отдельные слои?, срез 0…6?, начало блока?, конец с прибавкой?
            self.weights = [file[f"w{number}"] for number in range(len(self.plan))]
            self.shifts = [file[f"b{number}"] for number in range(len(self.plan))]

    def __call__(self, photo):
        image = prepare(photo)
        for (stride, depthwise, clip, start, add), weights, shift in zip(self.plan, self.weights, self.shifts):
            if start:
                before = image
            image = convolve(image, weights, stride, depthwise) + shift[:, None, None]
            if clip:
                image = np.clip(image, 0, 6)
            if add:
                image = image + before
        return image.mean(axis=(1, 2))
