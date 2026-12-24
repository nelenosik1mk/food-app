# 🍊 VELORA

*Find your balance.*

**Сфотографируйте блюдо — узнайте калории, белки, жиры и углеводы.**

### 👉 [Открыть сайт](https://velora-food.vercel.app)

Школьный проект на Python. Сайт узнаёт по фото 68 блюд: 36 казахской и соседних кухонь и 32 обычных и мировых.
Он проверяет еду по личной анкете и подбирает рецепты. На своём компьютере работает без интернета, и фото никуда не отправляются.

![Python 3.12](https://img.shields.io/badge/Python-3.12-C2410C) ![Flask](https://img.shields.io/badge/Flask-3.1-C2410C) ![68 блюд](https://img.shields.io/badge/блюд-68-FBBF24) ![224 теста](https://img.shields.io/badge/тестов-224-6B8E23)

| Фото | Результат | Дневник | Рецепты |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/screen_home.png" width="200" alt="Выбор фото"> | <img src="docs/images/screen_choose.png" width="200" alt="Калории и КБЖУ под фото"> | <img src="docs/images/screen_diary.png" width="200" alt="Дневник за неделю"> | <img src="docs/images/screen_recipes.png" width="200" alt="Подбор рецептов"> |

**Название:** Vitality (жизненная сила), Energy (энергия), Lifestyle (образ жизни), Optimization (улучшение), Rhythm (ритм), Awareness (осознанность).

## Что умеет

- 📷 **Узнаёт блюдо** по файлу или прямо с камеры компьютера и показывает три варианта
- 🔥 **Считает КБЖУ** порции и показывает, какая это часть дневной нормы
- ⚠️ **Предупреждает** об аллергенах, сахаре и соли по анкете
- 📒 **Ведёт дневник**: шкалы КБЖУ и витаминов, серия дней подряд
- 🍲 **Подбирает рецепты** из 71 по продуктам, которые есть дома

## Как это работает

```mermaid
flowchart LR
    A[Фото] --> B[MobileNetV2<br/>1280 чисел] --> C[Свой KNN<br/>голосование соседей] --> D[Три варианта] --> E[Человек выбирает<br/>блюдо и порцию] --> F[КБЖУ и проверка<br/>по анкете]
```

Нейросеть MobileNetV2 готовая, мы её не обучали. Алгоритм KNN реализован без готовой библиотеки, в `core/knn.py`.
Аллергены проверяют обычные условия `if`, а не нейросеть.

## Точность на новых фото

| Модель | Фото в тесте | Верно сразу | Верно среди трёх |
|---|---:|---:|---:|
| 36 блюд казахской и соседних кухонь | 2698 | **77,9 %** | 92,9 % |
| 32 обычных и мировых блюда | 1717 | **74,9 %** | 90,5 % |
| 17 овощей и фруктов | 1035 | **90,6 %** | 98,6 % |

На фото из интернета точность ниже: 27 из 40 для местных блюд. Вес порции и скрытые ингредиенты по фото узнать нельзя,
поэтому КБЖУ примерные. Подробности — в [таблице тестов](docs/testing/TESTS.md).

> **Это не медицинская рекомендация.** При аллергии и болезнях проверяйте состав сами.

## Запуск

Нужен Python 3.12. Команды для Mac и Linux:

```
git clone https://github.com/nelenosik1mk/food-app.git
cd food-app
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m app.main
```

Откройте http://127.0.0.1:5050. При первом запуске скачаются веса MobileNetV2 (14 МБ), дальше интернет не нужен.
Чтобы зайти с телефона в той же сети Wi-Fi, добавьте `--phone` и откройте `http://<адрес компьютера>:5050`.

## Версия в интернете

Отличия от запуска на компьютере:

- фото обрабатывает сервер, но не сохраняет;
- анкета и дневник хранятся только в браузере человека, общей базы нет, поэтому на другом устройстве аккаунт нужно создать заново;
- MobileNetV2 с теми же весами считает `core/light_network.py` на numpy: PyTorch для хостинга слишком большой. На 100 проверочных фото ответы совпали полностью.

Сборка: `.venv/bin/python -m online.build`, затем `vercel deploy --prod` из папки `online/site`.

## Что где лежит

| Папка | Что внутри |
|---|---|
| `app/` | сайт на Flask |
| `core/` | KNN, расчёт КБЖУ, проверка аллергий, рецепты |
| `ml/` | подготовка фото, обучение и тесты моделей |
| `data/` | состав блюд, рецепты, готовые модели |
| `docs/` | [разбор кода](docs/CODE_GUIDE.md), отчёты о точности |
| `online/` | сборка версии для интернета |
| `tests/` | автоматические тесты |

## Тесты и обучение

```
.venv/bin/python -m pytest
.venv/bin/python -m ml.prepare_data
.venv/bin/python -m ml.train
.venv/bin/python -m ml.train --kitchen world
.venv/bin/python -m ml.prepare_products
.venv/bin/python -m ml.train_products
```

Готовые модели уже лежат в `data/models`, для запуска сайта обучать ничего не нужно.
Фото для обучения мы не публикуем: скачайте наборы по ссылкам ниже. CAFD распакуйте в `data/cafd`
(папки `train`, `val`, `test`), UECFOOD-256 — в `data/uecfood/raw`, затем запустите `ml.prepare_food101` и `ml.prepare_uecfood`.

## Чужие данные и код

| Что | Источник | Лицензия |
|---|---|---|
| Фото блюд | [Central Asian Food Dataset](https://huggingface.co/datasets/issai/Central_Asian_Food_Dataset), Karabay и др., Nutrients, 2023, 15(7), 1728 | CC BY-NC 4.0 (на GitHub авторов указана MIT, соблюдаем более строгую) |
| Фото мировых блюд | [Food-101](https://huggingface.co/datasets/ethz/food101), Bossard и др., 2014 | лицензия фото не указана, фото не публикуем |
| Фото домашней еды | [UECFOOD-256](https://huggingface.co/datasets/kng-research/uecfood256), Kawano, Yanai | для исследований, фото не публикуем |
| Фото продуктов | [Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset), Klasson и др., arXiv:1901.00711 | MIT |
| Фото продуктов для проверки | [FoodiesFeed](https://www.foodiesfeed.com/license), список в `data/web_products/sources.csv` | аналог CC0 |
| Состав продуктов | [USDA FoodData Central](https://fdc.nal.usda.gov/), SR Legacy | см. сайт USDA |
| Сеть MobileNetV2 | torchvision, веса ImageNet | см. сайт PyTorch |
| Фото для доп. проверки | Wikimedia Commons, авторы в `data/web_photos/sources.csv` | у каждого фото своя |
| ИИ-помощник | Claude Code, подробно в `AI_USAGE.md` | — |

Проект учебный и некоммерческий: модели обучены в том числе на фото с лицензией CC BY-NC 4.0.
Код почти целиком написал ИИ-помощник под руководством команды.
