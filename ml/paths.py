"""Пути к данным в одном месте, чтобы не повторять их в каждом файле."""

from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
CAFD = DATA / "cafd"
FOOD101 = DATA / "food101"
FEATURES = ROOT / "data" / "features"
MODEL = ROOT / "data" / "models" / "knn_dishes.npz"
WORLD_MODEL = ROOT / "data" / "models" / "knn_world.npz"
MODELS = {"local": MODEL, "world": WORLD_MODEL}
PREFIX = {"local": "", "world": "world_"}  # начало имён файлов с отчётами
REPORT = ROOT / "docs" / "ml"
GROCERY = ROOT / "data" / "grocery" / "GroceryStoreDataset-master" / "dataset"
PRODUCTS_MODEL = ROOT / "data" / "models" / "knn_products.npz"
