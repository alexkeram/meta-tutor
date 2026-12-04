"""Работа с базой знаний: поиск по книгам, оглавление, текст страниц, открытие книги.

Запуск из корня проекта:

    uv run --project knowledge-base python knowledge-base/kb.py search "булева индексация numpy" --level 1
    uv run --project knowledge-base python knowledge-base/kb.py toc pointer-pytorch
    uv run --project knowledge-base python knowledge-base/kb.py pages pointer-pytorch 48-51
    uv run --project knowledge-base python knowledge-base/kb.py open pointer-pytorch 50
    uv run --project knowledge-base python knowledge-base/kb.py scan --add

search — отрывки из книг по смыслу запроса (запрос можно писать по-русски).
    --level N   только книги уровня не выше N (1 вводный, 2 средний, 3 продвинутый)
    --book ID   только одна книга
    --lang ru   только книги на этом языке
    -k N        сколько отрывков вернуть (по умолчанию 5)
toc    — оглавление книги со страницами PDF.
pages  — текст указанных страниц PDF.
open   — открыть книгу в браузере на странице PDF.
scan   — книги из books/, которых нет в catalog.json; с --add дописывает для них заготовки.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
import webbrowser
from pathlib import Path

# У bge-m3 веса только в формате .bin. Без этой настройки transformers после загрузки
# в фоне качает их копию в safetensors, и процесс не завершается, пока не докачает.
os.environ.setdefault("DISABLE_SAFETENSORS_CONVERSION", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

KB = Path(__file__).resolve().parent
BOOKS = KB / "books"
CONVERTED = KB / "converted"
INDEX = KB / "index"
MODEL_NAME = "BAAI/bge-m3"  # многоязычная модель: русский запрос находит английский текст

CATALOG = KB / "catalog.json"
BOOK_SUFFIXES = {".pdf", ".epub"}

# Chrome открывает PDF сразу на нужной странице (#page=N). Если его нет, берём браузер по умолчанию.
CHROME_PATHS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path.home() / r"AppData\Local\Google\Chrome\Application\chrome.exe",
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/usr/bin/google-chrome"),
    Path("/usr/bin/chromium"),
]


def load_catalog():
    if not CATALOG.exists():
        return []
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def save_catalog(entries):
    # Одна книга на строку: каталог удобно читать и править руками.
    lines = ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in entries)
    CATALOG.write_text(f"[\n{lines}\n]\n", encoding="utf-8")


def load_model():
    """Модель эмбеддингов на видеокарте, если она есть, иначе на процессоре."""
    import torch
    from sentence_transformers import SentenceTransformer

    if torch.cuda.is_available():
        device = "cuda"
    elif torch.backends.mps.is_available():
        device = "mps"
    else:
        device = "cpu"
    model = SentenceTransformer(MODEL_NAME, device=device)
    if device == "cuda":
        model.half()  # половинная точность: вдвое меньше видеопамяти
    model.max_seq_length = 512
    return model


def find_entry(book_id):
    for entry in load_catalog():
        if entry["id"] == book_id:
            return entry
    sys.exit(f"нет книги с id '{book_id}' в catalog.json")


def normalize(name):
    # Файлы, скопированные с Mac, хранят «й» и «ё» двумя символами. Приводим к одному виду.
    return unicodedata.normalize("NFC", name).lower()


def resolve(entry):
    """Исходный файл книги в books/ по подстроке match."""
    found = sorted(p for p in BOOKS.iterdir() if entry["match"] in normalize(p.name))
    return found[0] if found else None


def pdf_path(entry):
    """PDF, который индексируется и открывается: сам файл или конвертированный EPUB."""
    source = resolve(entry)
    if source is None:
        sys.exit(f"файл книги '{entry['id']}' не найден в {BOOKS}")
    if source.suffix.lower() == ".pdf":
        return source
    return CONVERTED / f"{entry['id']}.pdf"


def page_url(entry, page):
    return f"{pdf_path(entry).as_uri()}#page={page}"


def command_search(args):
    import chromadb

    if not (INDEX / "chroma.sqlite3").exists():
        sys.exit("индекс не построен: запусти build_index.py")
    catalog = {entry["id"]: entry for entry in load_catalog()}
    conditions = []
    if args.level:
        conditions.append({"level": {"$lte": args.level}})
    if args.book:
        conditions.append({"book": args.book})
    if args.lang:
        conditions.append({"lang": args.lang})
    where = None
    if len(conditions) == 1:
        where = conditions[0]
    elif conditions:
        where = {"$and": conditions}

    model = load_model()
    vector = model.encode([args.query], normalize_embeddings=True)[0].tolist()

    collection = chromadb.PersistentClient(path=str(INDEX)).get_collection("books")
    found = collection.query(query_embeddings=[vector], n_results=args.k, where=where)
    rows = zip(found["documents"][0], found["metadatas"][0], found["distances"][0])
    for number, (text, meta, distance) in enumerate(rows, start=1):
        entry = catalog.get(meta["book"], {"title": meta["book"]})
        printed = f", печатная {meta['label']}" if meta["label"] else ""
        print(
            f"{number}. {meta['book']} | уровень {meta['level']} | {entry['title']}\n"
            f"   раздел: {meta['chapter'] or 'нет в оглавлении'}\n"
            f"   PDF с. {meta['page']}{printed} | близость {1 - distance / 2:.2f}\n"
            f"   {text[:args.chars]}\n"
        )


def command_toc(args):
    import pymupdf

    doc = pymupdf.open(pdf_path(find_entry(args.book)))
    entries = [e for e in doc.get_toc() if e[0] <= args.depth]
    if not entries:
        print("в файле нет оглавления; ищи разделы через search")
    for level, title, page in entries:
        print(f"{'  ' * (level - 1)}{' '.join(str(title).split())} — PDF с. {page}")


def command_pages(args):
    import pymupdf

    first, _, last = args.range.partition("-")
    first, last = int(first), int(last or first)
    doc = pymupdf.open(pdf_path(find_entry(args.book)))
    if first < 1 or first > doc.page_count:
        sys.exit(f"в книге {doc.page_count} страниц PDF, страницы {first} нет")
    for number in range(first, min(last, doc.page_count) + 1):
        print(f"--- PDF с. {number} ---")
        print(doc[number - 1].get_text().strip())


def command_open(args):
    entry = find_entry(args.book)
    url = page_url(entry, args.page)
    chrome = next((p for p in CHROME_PATHS if p.exists()), None)
    if chrome is not None:
        subprocess.Popen([str(chrome), url])
    elif not webbrowser.open(url):
        sys.exit(f"браузер не найден. Открой адрес вручную: {url}")
    print(f"открыто: {entry['title']}, PDF с. {args.page}")
    print(url)


TRANSLIT = dict(zip(
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya".split(),
))


def clean_title(name):
    """Название из имени файла: без расширения, подчёркиваний и ведущих значков."""
    title = " ".join(Path(name).stem.replace("_", " ").split())
    return title.lstrip("+-–—#*· ").strip() or Path(name).stem


def make_id(name, taken):
    """Короткий идентификатор из имени файла: латиница, цифры и дефисы."""
    stem = "".join(TRANSLIT.get(char, char) for char in normalize(Path(name).stem))
    words = re.sub(r"[^a-z0-9]+", " ", stem).split()
    base = ""
    for word in words:  # не длиннее 40 символов и не обрывая слово
        if base and len(base) + 1 + len(word) > 40:
            break
        base = f"{base}-{word}" if base else word[:40]
    base = base or "book"
    book_id, number = base, 2
    while book_id in taken:
        book_id, number = f"{base}-{number}", number + 1
    return book_id


def command_scan(args):
    catalog = load_catalog()
    files = sorted(p for p in BOOKS.iterdir() if p.suffix.lower() in BOOK_SUFFIXES)
    missing = [p for p in files if not any(e["match"] in normalize(p.name) for e in catalog)]
    if not missing:
        print(f"все книги из books/ уже в каталоге ({len(catalog)})")
        return
    if not args.add:
        for path in missing:
            print(path.name)
        print(f"\nне в каталоге: {len(missing)}. Добавить заготовки: scan --add")
        return
    taken = {e["id"] for e in catalog}
    for path in missing:
        book_id = make_id(path.name, taken)
        taken.add(book_id)
        cyrillic = re.search("[а-яё]", normalize(path.name))
        catalog.append({
            "id": book_id,
            "match": normalize(path.name),
            "title": clean_title(path.name),
            "lang": "ru" if cyrillic else "en",
            "level": 2,
            "code": "",
            "topics": "",
        })
        print(f"+ {book_id}")
    save_catalog(catalog)
    print(f"\nдобавлено: {len(missing)}. Уточни title, level, lang, code и topics, затем запусти build_index.py")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="База знаний по книгам")
    commands = parser.add_subparsers(dest="command", required=True)

    search = commands.add_parser("search")
    search.add_argument("query")
    search.add_argument("--level", type=int)
    search.add_argument("--book")
    search.add_argument("--lang")
    search.add_argument("-k", type=int, default=5)
    search.add_argument("--chars", type=int, default=350)
    search.set_defaults(run=command_search)

    toc = commands.add_parser("toc")
    toc.add_argument("book")
    toc.add_argument("--depth", type=int, default=2)
    toc.set_defaults(run=command_toc)

    pages = commands.add_parser("pages")
    pages.add_argument("book")
    pages.add_argument("range")
    pages.set_defaults(run=command_pages)

    opener = commands.add_parser("open")
    opener.add_argument("book")
    opener.add_argument("page", type=int)
    opener.set_defaults(run=command_open)

    scan = commands.add_parser("scan")
    scan.add_argument("--add", action="store_true")
    scan.set_defaults(run=command_scan)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
