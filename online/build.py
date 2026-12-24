"""Собирает папку online/site для Vercel: только то, что нужно сайту.

Запуск: .venv/bin/python -m online.build, затем vercel deploy --prod из online/site
"""

import shutil

import numpy as np
import torch
from torchvision import models
from torchvision.models.mobilenetv2 import InvertedResidual

from ml.paths import MODELS, PRODUCTS_MODEL, REPORT, ROOT

SITE = ROOT / "online" / "site"
LIGHT = ROOT / "data" / "models" / "mobilenet_light.npz"
REPORTS = ["test", "world_test", "web_photos", "products_test", "web_products"]
LIBRARIES = ["Flask", "numpy", "pillow"]  # те же версии, что в requirements.txt


def save_weights():
    """Сохраняет веса MobileNetV2 без PyTorch. Свёртку и нормировку сразу объединяем."""
    network = models.mobilenet_v2(weights=None)
    state = models.MobileNet_V2_Weights.IMAGENET1K_V1.get_state_dict(model_dir=str(ROOT / "data" / "models"))
    network.load_state_dict(state)
    plan, arrays = [], {}
    for block in network.features:
        layers = list(block.modules())
        convolutions = [layer for layer in layers if isinstance(layer, torch.nn.Conv2d)]
        norms = [layer for layer in layers if isinstance(layer, torch.nn.BatchNorm2d)]
        residual = isinstance(block, InvertedResidual)
        for index, (convolution, norm) in enumerate(zip(convolutions, norms)):
            last = index == len(convolutions) - 1
            scale = norm.weight / torch.sqrt(norm.running_var + norm.eps)
            arrays[f"w{len(plan)}"] = (convolution.weight * scale[:, None, None, None]).detach().numpy()
            arrays[f"b{len(plan)}"] = (norm.bias - norm.running_mean * scale).detach().numpy()
            plan.append([convolution.stride[0], convolution.groups > 1, not (residual and last),
                         index == 0, last and residual and block.use_res_connect])
    np.savez(LIGHT, plan=np.array(plan, dtype=int), **arrays)


def main():
    save_weights()
    SITE.mkdir(exist_ok=True)
    for old in SITE.iterdir():
        if old.name != ".vercel":  # там записано, какой это проект на Vercel
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    for folder in ["app", "core"]:
        shutil.copytree(ROOT / folder, SITE / folder, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    files = [ROOT / "ml" / "__init__.py", ROOT / "ml" / "paths.py", LIGHT, PRODUCTS_MODEL, *MODELS.values(),
             *(REPORT / f"{name}.json" for name in REPORTS),
             *(ROOT / "data").glob("*.csv"), *(ROOT / "data").glob("*recipes.json")]
    for file in files:
        place = SITE / file.relative_to(ROOT)
        place.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(file, place)
    lines = (ROOT / "requirements.txt").read_text().splitlines()
    (SITE / "requirements.txt").write_text("\n".join(x for x in lines if x.split("==")[0] in LIBRARIES) + "\n")
    # Без этой подсказки Vercel раздаёт файлы как есть и не запускает сайт. fra1 — Франкфурт
    (SITE / "vercel.json").write_text('{"framework": "flask", "regions": ["fra1"]}\n')
    (SITE / ".python-version").write_text("3.12\n")
    print("Готово:", SITE)


if __name__ == "__main__":
    main()
