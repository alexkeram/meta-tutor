"""Knowledge base: search the books, read a table of contents or page text, open a book.

Run from the repo root:

    uv run --project knowledge-base python knowledge-base/kb.py search "numpy boolean indexing" --level 1
    uv run --project knowledge-base python knowledge-base/kb.py toc pointer-pytorch
    uv run --project knowledge-base python knowledge-base/kb.py pages pointer-pytorch 48-51
    uv run --project knowledge-base python knowledge-base/kb.py open pointer-pytorch 50
    uv run --project knowledge-base python knowledge-base/kb.py scan --add

search — passages that match the query by meaning (the query may be in Russian).
    --level N   only books with level <= N (1 intro, 2 intermediate, 3 advanced)
    --book ID   only one book
    --lang ru   only books in this language
    -k N        how many passages to return (default 5)
    --chars N   how many characters of each passage to print (default 350)
toc    — table of contents with PDF pages.
pages  — text of the given PDF pages.
open   — open the book in the browser at a PDF page.
    --start TEXT  mark the line with this phrase green: start reading here
    --stop TEXT   mark the line with this phrase red: stop before it (searched up to 15 pages on)
scan   — books in books/ that are missing from catalog.json; --add appends draft entries for them.

search, toc, pages, open_page and the plan functions (read_plan, write_plan, edit_plan) return
data; the MCP server server.py calls them too. learning-plan.md and day_NN/ are in the project
folder: the repo root, or METATUTOR_PROJECT. Books, the catalog and the index live next to this
script, or in METATUTOR_DATA.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
import webbrowser
from functools import cache
from pathlib import Path

# bge-m3 ships only .bin weights. Without this setting transformers downloads a safetensors
# copy in the background after loading, and the process does not exit until that finishes.
os.environ.setdefault("DISABLE_SAFETENSORS_CONVERSION", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

KB = Path(__file__).resolve().parent
DATA = Path(os.environ.get("METATUTOR_DATA") or KB)
BOOKS = DATA / "books"
CONVERTED = DATA / "converted"
INDEX = DATA / "index"
CATALOG = DATA / "catalog.json"
# The user's project: the learning plan and the day_NN/ prototypes. By default the repo root,
# resolved from this file, so Claude Desktop finds it from any working dir.
PROJECT = Path(os.environ.get("METATUTOR_PROJECT") or KB.parent)
PLAN = PROJECT / "learning-plan.md"
STUDY = PROJECT              # the day_NN/ prototype folders sit next to the plan
CODE_SKIP = {"__pycache__", ".ipynb_checkpoints", ".venv"}
MAX_CODE_BYTES = 200_000     # one read must not flood the context
MODEL_NAME = "BAAI/bge-m3"  # multilingual: a Russian query finds English text

BOOK_SUFFIXES = {".pdf", ".epub"}

# Chrome opens a PDF at the right page (#page=N). Without Chrome, use the default browser.
CHROME_PATHS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path.home() / r"AppData\Local\Google\Chrome\Application\chrome.exe",
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/usr/bin/google-chrome"),
    Path("/usr/bin/chromium"),
]


class KBError(Exception):
    """An error for the user: the CLI prints it and exits, the server returns it to the agent."""


def load_catalog():
    if not CATALOG.exists():
        return []
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def save_catalog(entries):
    # One book per line, so the catalog is easy to read and edit by hand.
    lines = ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in entries)
    CATALOG.write_text(f"[\n{lines}\n]\n", encoding="utf-8")


@cache
def load_model():
    """Embedding model on the GPU if there is one, otherwise on the CPU.

    Loaded once per process: the server keeps it in memory between requests.
    """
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
        model.half()  # half precision: half the GPU memory
    model.max_seq_length = 512
    return model


def find_entry(book_id):
    for entry in load_catalog():
        if entry["id"] == book_id:
            return entry
    raise KBError(f"no book with id '{book_id}' in catalog.json")


def normalize(name):
    # Files copied from a Mac store й and ё as two characters each. Normalize to one form.
    return unicodedata.normalize("NFC", name).lower()


def resolve(entry):
    """The book's source file in books/, found by the match substring."""
    found = sorted(p for p in BOOKS.iterdir() if entry["match"] in normalize(p.name))
    return found[0] if found else None


def pdf_path(entry):
    """The PDF that gets indexed and opened: the file itself or the converted EPUB."""
    source = resolve(entry)
    if source is None:
        raise KBError(f"book file for '{entry['id']}' not found in {BOOKS}")
    if source.suffix.lower() == ".pdf":
        return source
    return CONVERTED / f"{entry['id']}.pdf"


def page_url(entry, page):
    return f"{pdf_path(entry).as_uri()}#page={page}"


def search(query, level=None, book=None, lang=None, k=5):
    """Passages that match the query by meaning, closest first."""
    import chromadb

    if not (INDEX / "chroma.sqlite3").exists():
        raise KBError("the index is not built: run build_index.py (launch.py index)")
    catalog = {entry["id"]: entry for entry in load_catalog()}
    conditions = []
    if level:
        conditions.append({"level": {"$lte": level}})
    if book:
        conditions.append({"book": book})
    if lang:
        conditions.append({"lang": lang})
    where = None
    if len(conditions) == 1:
        where = conditions[0]
    elif conditions:
        where = {"$and": conditions}

    vector = load_model().encode([query], normalize_embeddings=True, show_progress_bar=False)[0].tolist()
    collection = chromadb.PersistentClient(path=str(INDEX)).get_collection("books")
    found = collection.query(query_embeddings=[vector], n_results=k, where=where)
    hits = []
    for text, meta, distance in zip(found["documents"][0], found["metadatas"][0], found["distances"][0]):
        hits.append({
            "book": meta["book"],
            "title": catalog.get(meta["book"], {}).get("title", meta["book"]),
            "level": meta["level"],
            "chapter": meta["chapter"],
            "page": meta["page"],
            "label": meta["label"],  # printed page number, if the PDF has one
            "score": round(1 - distance / 2, 2),  # cosine similarity
            "text": text,
        })
    return hits


def toc(book, depth=2):
    """Table of contents: level, title, PDF page.

    If fewer than 3 entries fit within depth (some PDFs nest every chapter
    under one bookmark), the depth is increased until at least 3 fit.
    """
    import pymupdf

    doc = pymupdf.open(pdf_path(find_entry(book)))
    outline = doc.get_toc()
    deepest = max((level for level, _, _ in outline), default=0)
    while depth < deepest and sum(level <= depth for level, _, _ in outline) < 3:
        depth += 1
    return [
        {"level": level, "title": " ".join(str(title).split()), "page": page}
        for level, title, page in outline
        if level <= depth
    ]


def parse_range(text):
    """'48-51' -> (48, 51), '50' -> (50, 50)."""
    first, _, last = str(text).partition("-")
    try:
        return int(first), int(last or first)
    except ValueError:
        raise KBError(f"write a page range as 48-51 or 50, got '{text}'") from None


def pages(book, first, last):
    """Text of PDF pages from first to last inclusive."""
    import pymupdf

    doc = pymupdf.open(pdf_path(find_entry(book)))
    if first < 1 or first > doc.page_count:
        raise KBError(f"the book has {doc.page_count} PDF pages, there is no page {first}")
    return [
        {"page": number, "text": doc[number - 1].get_text().strip()}
        for number in range(first, min(last, doc.page_count) + 1)
    ]


START_COLOR = (0.55, 0.9, 0.55)   # green: the line to start reading from
STOP_COLOR = (1.0, 0.6, 0.6)      # red: the line to stop before
STOP_LOOKAHEAD = 15               # how many pages after the start to look for the stop line


def normalize_line(text):
    """Lowercase, ligatures expanded (NFKC turns 'ﬁ' into 'fi'), whitespace collapsed."""
    return " ".join(unicodedata.normalize("NFKC", text).lower().split())


def find_line(page, phrase, below=None):
    """Rectangle of the first text line that contains the phrase or with which the phrase starts.

    below: only lines lower on the page than this y coordinate.
    """
    import pymupdf

    wanted = normalize_line(phrase)
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            rect = pymupdf.Rect(line["bbox"])
            if below is not None and rect.y0 <= below:
                continue
            text = normalize_line("".join(span["text"] for span in line["spans"]))
            if wanted in text or (len(text) >= 10 and wanted.startswith(text)):
                return rect
    return None


def mark_bounds(entry, page, start, stop):
    """Copy the book with the start line marked green and the stop line red.

    Returns the copy's path and notes about phrases that were not found.
    The source file is never changed.
    """
    import pymupdf

    doc = pymupdf.open(pdf_path(entry))
    if page < 1 or page > doc.page_count:
        raise KBError(f"the book has {doc.page_count} PDF pages, there is no page {page}")
    notes = []
    start_y = None  # on the start page the stop line must be below the start line
    for phrase, color, first, last, name in [
        (start, START_COLOR, page, page, "start"),
        (stop, STOP_COLOR, page, min(page + STOP_LOOKAHEAD, doc.page_count), "stop"),
    ]:
        if not phrase:
            continue
        for number in range(first, last + 1):
            # Keep the page in a variable: an annotation of a garbage-collected page is unusable.
            current = doc[number - 1]
            rect = find_line(current, phrase, start_y if number == page else None)
            if color == START_COLOR and rect is not None:
                start_y = rect.y0
            if rect is not None:
                annot = current.add_highlight_annot(rect)
                annot.set_colors(stroke=color)
                annot.update()
                break
        else:
            notes.append(f"{name} line \"{phrase}\" not found on pages {first}-{last}")
    # One file per card: the browser may still hold the previous copy open (Windows locks it).
    # Same arguments give the same copy, so a locked file that already exists is reused.
    key = hashlib.sha1(repr((entry["id"], page, start, stop)).encode()).hexdigest()[:10]
    target = CONVERTED / f"_card_{key}.pdf"
    CONVERTED.mkdir(parents=True, exist_ok=True)
    for old in CONVERTED.glob("_card_*.pdf"):
        if old != target:
            try:
                old.unlink()
            except OSError:
                pass  # still open in the browser; removed next time
    try:
        doc.save(target, garbage=1)
    except Exception:
        if not target.exists():
            raise
    return target, notes


def list_code():
    """Files in the day_NN/ folders: relative path and size in bytes."""
    files = []
    for folder in sorted(STUDY.glob("day_*")):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and not CODE_SKIP & set(path.relative_to(STUDY).parts):
                files.append({"path": path.relative_to(STUDY).as_posix(), "bytes": path.stat().st_size})
    return files


def read_code(relative):
    """Text of one file inside a day_NN/ folder. Read only: nothing outside day_* is reachable."""
    path = (STUDY / relative).resolve()
    inside = path.relative_to(STUDY.resolve()).parts if path.is_relative_to(STUDY.resolve()) else ()
    if len(inside) < 2 or not inside[0].startswith("day_"):
        raise KBError(f"only files inside day_* folders can be read, got '{relative}'")
    if not path.is_file():
        raise KBError(f"no file '{relative}'. read_code without a path lists the files")
    if path.stat().st_size > MAX_CODE_BYTES:
        raise KBError(f"file '{relative}' is over {MAX_CODE_BYTES // 1000} KB: that is data, not code")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise KBError(f"file '{relative}' is not text") from None


def read_plan():
    """Text of learning-plan.md with '\\n' line ends."""
    if not PLAN.exists():
        raise KBError(f"no plan yet: {PLAN}. Create it from the state-template.md template")
    return PLAN.read_text(encoding="utf-8")


def write_plan(text):
    """Write learning-plan.md, keeping the previous version as learning-plan.md.bak.

    Keeps the file's line ends: the IDE and the chat may edit the same file.
    """
    newline = "\n"
    if PLAN.exists():
        if b"\r\n" in PLAN.read_bytes():
            newline = "\r\n"
        PLAN.replace(PLAN.with_name(PLAN.name + ".bak"))
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    PLAN.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline=newline)


def edit_plan(edits):
    """Apply (old, new) replacements in order and write once. Each old must occur exactly once
    in the text as it stands when that edit is applied; otherwise nothing is written."""
    text = read_plan()
    for number, (old, new) in enumerate(edits, start=1):
        old, new = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
        count = text.count(old) if old else 0
        if count != 1:
            found = "not found" if count == 0 else f"found {count} times"
            raise KBError(f"edit {number}: old text {found}, the plan is unchanged. Read the plan again")
        text = text.replace(old, new)
    write_plan(text)


def open_page(book, page, start=None, stop=None):
    """Open the book in the user's browser at a PDF page.

    start and stop are short phrases from the lines where reading starts and before which
    it stops; those lines are marked in a copy of the book. Returns the title, the URL
    and notes about phrases that were not found.
    """
    entry = find_entry(book)
    notes = []
    if start or stop:
        path, notes = mark_bounds(entry, page, start, stop)
        url = f"{path.as_uri()}#page={page}"
    else:
        url = page_url(entry, page)
    chrome = next((p for p in CHROME_PATHS if p.exists()), None)
    if chrome is not None:
        subprocess.Popen([str(chrome), url])
    elif not webbrowser.open(url):
        raise KBError(f"no browser found. Open the address yourself: {url}")
    return entry["title"], url, notes


def command_search(args):
    hits = search(args.query, args.level, args.book, args.lang, args.k)
    for number, hit in enumerate(hits, start=1):
        printed = f", printed {hit['label']}" if hit["label"] else ""
        print(
            f"{number}. {hit['book']} | level {hit['level']} | {hit['title']}\n"
            f"   section: {hit['chapter'] or 'not in the table of contents'}\n"
            f"   PDF p. {hit['page']}{printed} | similarity {hit['score']:.2f}\n"
            f"   {hit['text'][:args.chars]}\n"
        )


def command_toc(args):
    entries = toc(args.book, args.depth)
    if not entries:
        print("the file has no table of contents; find sections with search")
    for item in entries:
        print(f"{'  ' * (item['level'] - 1)}{item['title']} - PDF p. {item['page']}")


def command_pages(args):
    for item in pages(args.book, *parse_range(args.range)):
        print(f"--- PDF p. {item['page']} ---")
        print(item["text"])


def command_open(args):
    title, url, notes = open_page(args.book, args.page, args.start, args.stop)
    print(f"opened: {title}, PDF p. {args.page}")
    print(url)
    for note in notes:
        print(note)


TRANSLIT = dict(zip(
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya".split(),
))


def clean_title(name):
    """Title from a filename: no extension, no underscores, no leading symbols."""
    title = " ".join(Path(name).stem.replace("_", " ").split())
    return title.lstrip("+-–—#*· ").strip() or Path(name).stem


def make_id(name, taken):
    """Short id from a filename: Latin letters, digits and hyphens."""
    stem = "".join(TRANSLIT.get(char, char) for char in normalize(Path(name).stem))
    words = re.sub(r"[^a-z0-9]+", " ", stem).split()
    base = ""
    for word in words:  # at most 40 characters, without cutting a word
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
        print(f"all books in books/ are already in the catalog ({len(catalog)})")
        return
    if not args.add:
        for path in missing:
            print(path.name)
        print(f"\nnot in the catalog: {len(missing)}. Add draft entries: scan --add")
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
    print(f"\nadded: {len(missing)}. Fill in title, level, lang, code and topics, then build the index: build_index.py (launch.py index)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Knowledge base over the books")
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
    opener.add_argument("--start", help="phrase from the line to start reading from (marked green)")
    opener.add_argument("--stop", help="phrase from the line to stop before (marked red)")
    opener.set_defaults(run=command_open)

    scan = commands.add_parser("scan")
    scan.add_argument("--add", action="store_true")
    scan.set_defaults(run=command_scan)

    args = parser.parse_args()
    try:
        args.run(args)
    except KBError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
