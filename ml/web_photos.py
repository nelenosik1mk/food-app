"""Скачивает фото блюд с открытой лицензией с Wikimedia Commons.

Это НЕ наши фото. Они нужны для дополнительной проверки модели на снимках
не из датасета. Автор и лицензия каждого файла — в data/web_photos/sources.csv
Запуск: .venv/bin/python -m ml.web_photos
"""

import csv
import html
import json
import re
import time
import urllib.parse
import urllib.request

from ml.paths import ROOT

FOLDER = ROOT / "data" / "web_photos"
API = "https://commons.wikimedia.org/w/api.php?"
HEADERS = {"User-Agent": "school-food-classifier/1.0 (educational project)"}
PER_DISH = 5
SEARCHES = {
    "plov": "Uzbek plov", "beshbarmak": "beshbarmak", "manty": "manti Kazakhstan OR Uzbek manti",
    "samsa": "samsa Uzbekistan food", "cheburek": "chebureki", "bauyrsak": "baursak",
    "lagman": "lagman soup", "shorpa": "shurpa soup", "shashlyk": "shashlik skewers",
    "chak-chak": "chak-chak", "hvorost": "angel wings khvorost", "kurt": "qurt cheese balls",
    "achichuk": "achichuk salad", "kazy": "kazy sausage horse", "lyulya": "lula kebab",
    "tushpara-dry": "pelmeni plate", "tushpara": "pelmeni soup", "doner": "doner kebab sandwich",
    "broth": "clear broth bowl", "naryn": "naryn dish noodles", "sushki": "sushki bread rings",
    "suzbe": "tvorog", "airan": "ayran glass", "kymyz": "kumis bowl",
}


def download(url):
    """Скачивает ответ сервера, при отказе ждёт и пробует ещё раз."""
    for pause in [2, 30, 60]:  # сервер просит не торопиться
        time.sleep(pause)
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            return urllib.request.urlopen(request, timeout=30).read()
        except OSError as error:
            problem = error
    print("Не скачалось:", url[:90], problem)
    return None


def find_photos(text):
    """Ищет снимки и возвращает описания файлов."""
    query = {"action": "query", "format": "json", "generator": "search",
             "gsrsearch": f"{text} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": PER_DISH,
             "prop": "imageinfo", "iiprop": "url|extmetadata|mime", "iiurlwidth": 500}
    for _ in range(6):
        answer = json.loads(download(API + urllib.parse.urlencode(query)) or "{}")
        if answer and "error" not in answer:
            break
        time.sleep(15)  # поиск перегружен, пробуем позже
    pages = answer.get("query", {}).get("pages", {})
    return sorted(pages.values(), key=lambda page: page["index"])


def main():
    rows = [["файл", "блюдо", "название", "автор", "лицензия", "страница"]]
    for label, text in SEARCHES.items():
        pages = find_photos(text)
        print(label, len(pages))
        for number, page in enumerate(pages, start=1):
            info = page["imageinfo"][0]
            about = info["extmetadata"]
            picture = download(info["thumburl"])
            if picture is None:
                continue
            name = f"{label}_{number}.jpg"
            (FOLDER / name).write_bytes(picture)
            author = re.sub(r"<[^>]+>", "", about.get("Artist", {}).get("value", "не указан"))
            rows.append([name, label, page["title"], html.unescape(author).strip(),
                         about.get("LicenseShortName", {}).get("value", "?"), info["descriptionurl"]])
    with open(FOLDER / "sources.csv", "w", encoding="utf-8-sig", newline="") as file:
        csv.writer(file).writerows(rows)
    print(f"Скачано: {len(rows) - 1}")


if __name__ == "__main__":
    main()
