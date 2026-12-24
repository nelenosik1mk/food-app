"""Список блюд, которые умеет узнавать наша модель.

Ключ — короткое имя класса, name — название для людей,
folders — папки с фото. По умолчанию это набор CAFD, а если есть
source, то другой набор (food101).
"""

DISHES = {
    "plov": {"name": "Плов", "folders": ["plov"]},
    # Бешбармак с казы и без казы для пользователя одно блюдо, поэтому объединяем
    "beshbarmak": {"name": "Бешбармак", "folders": ["beshbarmak-w-kazy", "beshbarmak-wo-kazy"]},
    "manty": {"name": "Манты", "folders": ["manty"]},
    "samsa": {"name": "Самса", "folders": ["samsa"]},
    "cheburek": {"name": "Чебурек", "folders": ["cheburek"]},
    "bauyrsak": {"name": "Баурсаки", "folders": ["bauyrsak"]},
    "shelpek": {"name": "Шелпек", "folders": ["shelpek"]},
    "taba-nan": {"name": "Таба-нан", "folders": ["taba-nan"]},
    "kuyrdak": {"name": "Куырдак", "folders": ["kuyrdak"]},
    "lagman": {"name": "Лагман с бульоном", "folders": ["lagman-w-soup"]},
    "shorpa": {"name": "Шорпа", "folders": ["shorpa"]},
    "tushpara": {"name": "Тушпара (пельмени) в бульоне", "folders": ["tushpara-w-soup"]},
    # Курицу и мясо на фото почти не отличить: вид мяса приложение спросит у человека
    "shashlyk": {"name": "Шашлык кусочками", "folders": [
        "shashlyk-kuskovoi", "shashlyk-kuskovoi-v", "shashlyk-chicken", "shashlyk-chicken-v"]},
    "chak-chak": {"name": "Чак-чак", "folders": ["chak-chak"]},
    "hvorost": {"name": "Хворост", "folders": ["hvorost"]},
    "irimshik": {"name": "Иримшик", "folders": ["irimshik"]},
    "kurt": {"name": "Курт", "folders": ["kurt"]},
    "achichuk": {"name": "Ачичук (салат)", "folders": ["achichuk"]},
    "nauryz-kozhe": {"name": "Наурыз-коже", "folders": ["nauryz-kozhe"]},
    "kazy": {"name": "Казы и карта", "folders": ["kazy-karta"]},
    "lyulya": {"name": "Люля-кебаб", "folders": ["shashlyk-minced-meat"]},
    "lagman-dry": {"name": "Лагман без бульона или жареный", "folders": ["lagman-wo-soup", "lagman-fried"]},
    "tushpara-dry": {"name": "Тушпара (пельмени) без бульона", "folders": ["tushpara-wo-soup"]},
    "tushpara-fried": {"name": "Тушпара жареная", "folders": ["tushpara-fried"]},
    "doner": {"name": "Донер", "folders": ["doner-nan", "doner-lavash"]},
    "broth": {"name": "Бульон", "folders": ["soup-plain"]},
    "naryn": {"name": "Нарын", "folders": ["naryn"]},
    "orama": {"name": "Орама", "folders": ["orama"]},
    "asip": {"name": "Асип", "folders": ["asip"]},
    "sheep-head": {"name": "Баранья голова", "folders": ["sheep-head"]},
    "kattama": {"name": "Каттама-нан", "folders": ["kattama-nan"]},
    "sushki": {"name": "Сушки", "folders": ["sushki"]},
    "talkan": {"name": "Талкан и жент", "folders": ["talkan-zhent"]},
    "suzbe": {"name": "Сузбе (творог)", "folders": ["suzbe"]},
    "airan": {"name": "Айран и катык", "folders": ["airan-katyk"]},
    "kymyz": {"name": "Кумыс и кымыран", "folders": ["kymyz-kymyran"]},
    # Популярные блюда мира. Фото из набора Food-101
    "steak": {"name": "Стейк", "source": "food101", "folders": ["steak", "filet_mignon"]},
    "sushi": {"name": "Суши и роллы", "source": "food101", "folders": ["sushi"]},
    "sashimi": {"name": "Сашими", "source": "food101", "folders": ["sashimi"]},
    "chicken-wings": {"name": "Куриные крылья", "source": "food101", "folders": ["chicken_wings"]},
    "chicken-curry": {"name": "Курица карри", "source": "food101", "folders": ["chicken_curry"]},
    "fried-rice": {"name": "Жареный рис", "source": "food101", "folders": ["fried_rice"]},
    "pizza": {"name": "Пицца", "source": "food101", "folders": ["pizza"]},
    "burger": {"name": "Бургер", "source": "food101", "folders": ["hamburger"]},
    "fries": {"name": "Картофель фри", "source": "food101", "folders": ["french_fries"]},
    "hot-dog": {"name": "Хот-дог", "source": "food101", "folders": ["hot_dog"]},
    "ramen": {"name": "Рамен", "source": "food101", "folders": ["ramen"]},
    "bolognese": {"name": "Спагетти болоньезе", "source": "food101", "folders": ["spaghetti_bolognese"]},
    "carbonara": {"name": "Паста карбонара", "source": "food101", "folders": ["spaghetti_carbonara"]},
    "caesar": {"name": "Салат «Цезарь»", "source": "food101", "folders": ["caesar_salad"]},
    "greek-salad": {"name": "Греческий салат", "source": "food101", "folders": ["greek_salad"]},
    "omelette": {"name": "Омлет", "source": "food101", "folders": ["omelette"]},
    "pancakes": {"name": "Панкейки", "source": "food101", "folders": ["pancakes"]},
    "grilled-salmon": {"name": "Лосось на гриле", "source": "food101", "folders": ["grilled_salmon"]},
    "club-sandwich": {"name": "Клаб-сэндвич", "source": "food101", "folders": ["club_sandwich"]},
    "donuts": {"name": "Пончики", "source": "food101", "folders": ["donuts"]},
    "cheesecake": {"name": "Чизкейк", "source": "food101", "folders": ["cheesecake"]},
    # Обычная домашняя еда. Фото из набора UECFOOD-256
    "rice-chicken": {"name": "Рис с курицей", "source": "uecfood", "folders": ["rice-chicken"]},
    "rice": {"name": "Рис отварной", "source": "uecfood", "folders": ["rice"]},
    "fried-chicken": {"name": "Жареная курица", "source": "uecfood", "folders": ["fried-chicken"]},
    "cutlets": {"name": "Котлеты", "source": "uecfood", "folders": ["cutlets"]},
    "fried-eggs": {"name": "Яичница", "source": "uecfood", "folders": ["fried-eggs"]},
    "sausages": {"name": "Сосиски", "source": "uecfood", "folders": ["sausages"]},
    "fried-fish": {"name": "Жареная рыба", "source": "uecfood", "folders": ["fried-fish"]},
    "potatoes-meat": {"name": "Картошка с мясом", "source": "uecfood", "folders": ["potatoes-meat"]},
    "vegetable-salad": {"name": "Овощной салат", "source": "uecfood", "folders": ["vegetable-salad"]},
    "oatmeal": {"name": "Овсяная каша", "source": "uecfood", "folders": ["oatmeal"]},
    "mac-cheese": {"name": "Макароны с сыром", "source": "food101", "folders": ["macaroni_and_cheese"]},
}

# Две кухни — две модели. Если смешать всё, местные блюда путаются с мировыми
KITCHENS = {"local": "Казахская и соседи", "world": "Обычная и мировая"}


def kitchen_of(label):
    """К какой кухне относится блюдо."""
    return "world" if "source" in DISHES[label] else "local"
