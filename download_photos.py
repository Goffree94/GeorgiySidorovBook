#!/usr/bin/env python3
"""Скачать все фотографии шести разделов «Геосида» в одну папку photos/.

Запуск из каталога проекта: python download_photos.py
Нужен только Python 3, дополнительные библиотеки не требуются.
Повторный запуск не загружает уже существующие непустые файлы.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

BASE_URL = "https://tsput.ru/res/fizika/4/Life/"
PAGES = ("g1.htm", "g2.htm", "g3.htm", "g4.htm", "g5.htm", "g9.htm")
OUT_DIR = Path(__file__).resolve().parent / "photos"
SITE_PATH = urlsplit(BASE_URL).path
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; GeosidArchive/1.0)"}

# Кнопки старого интерфейса и пустые пиксели не являются фотографиями.
INTERFACE_IMAGES = {
    "images/1X1.gif", "images/previous.gif", "images/next.gif",
    "images/home.gif", "images/bl.jpg", "images/br.jpg",
}


class ImageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "img":
            src = dict(attrs).get("src")
            if src:
                self.images.append(src.strip())


def request_bytes(url: str) -> bytes:
    parts = urlsplit(url)
    # Пробелы встречаются в старых именах файлов; экранируем их для HTTP.
    safe_url = urlunsplit((parts.scheme, parts.netloc,
                           quote(unquote(parts.path), safe="/"), parts.query, ""))
    with urlopen(Request(safe_url, headers=HEADERS), timeout=35) as response:
        return response.read()


def local_filename(src: str) -> str:
    """Путь Wologda/dom.jpg -> photos/Wologda__dom.jpg (без вложенных папок)."""
    path = unquote(urlsplit(urljoin(BASE_URL, src)).path)
    relative = path[len(SITE_PATH):]
    return re.sub(r"[^A-Za-z0-9._-]+", "_", relative.replace("/", "__"))


def collect_images() -> dict[str, str]:
    images: dict[str, str] = {}
    for page in PAGES:
        html = request_bytes(urljoin(BASE_URL, page)).decode("cp1251", errors="replace")
        parser = ImageParser()
        parser.feed(html)
        print(f"{page}: найдено {len(parser.images)} изображений")
        for src in parser.images:
            if src in INTERFACE_IMAGES:
                continue
            url = urljoin(BASE_URL, src)
            parts = urlsplit(url)
            if parts.scheme != "https" or parts.hostname != "tsput.ru" or not parts.path.startswith(SITE_PATH):
                print(f"  пропущен сторонний адрес: {src}")
                continue
            filename = local_filename(src)
            if filename in images and images[filename] != url:
                raise ValueError(f"Совпадение имен: {images[filename]} и {url}")
            images[filename] = url
    return images


def download_one(filename: str, url: str) -> tuple[str, str]:
    destination = OUT_DIR / filename
    if destination.is_file() and destination.stat().st_size:
        return filename, "уже есть"
    for attempt in range(3):
        try:
            data = request_bytes(url)
            if not data:
                raise ValueError("пустой ответ")
            destination.write_bytes(data)
            return filename, "скачано"
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)
    raise RuntimeError("недостижимый код")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        images = collect_images()
    except Exception as exc:
        print(f"Не удалось прочитать исходные страницы: {exc}", file=sys.stderr)
        return 1
    print(f"Всего уникальных иллюстраций: {len(images)}. Папка: {OUT_DIR}")
    errors: list[tuple[str, str]] = []
    downloaded = 0
    with ThreadPoolExecutor(max_workers=5) as executor:
        tasks = {executor.submit(download_one, name, url): name
                 for name, url in images.items()}
        for future in as_completed(tasks):
            name = tasks[future]
            try:
                _, status = future.result()
                if status == "скачано":
                    downloaded += 1
                print(f"  {status}: {name}")
            except Exception as exc:
                print(f"  ОШИБКА: {name}: {exc}", file=sys.stderr)
                errors.append((name, str(exc)))
    print(f"Готово: скачано {downloaded}, ошибок {len(errors)}.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
