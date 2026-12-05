"""Build the vector index for the books in catalog.json.

Run from the repo root:

    uv run --project knowledge-base python knowledge-base/build_index.py

Books already in the index are skipped. To rebuild one book:

    uv run --project knowledge-base python knowledge-base/build_index.py --rebuild pointer-pytorch

For each book in the catalog:
1. Find the file in books/ by the "match" substring.
2. Convert an EPUB to PDF once (converted/), so pages keep fixed numbers.
3. Extract text page by page, split it into chunks, embed them (on the GPU if there is one).
4. Store the chunks in ChromaDB (index/) with metadata: book, level, chapter, page.
"""

import sys

import chromadb
import pymupdf

from kb import BOOKS, CONVERTED, INDEX, load_catalog, load_model, pdf_path, resolve

CHUNK_CHARS = 1200  # approximate chunk size
MIN_PAGE_CHARS = 150  # shorter pages count as empty (covers, images)


def ensure_pdf(entry):
    """Path to the book's PDF; an EPUB is converted on first use."""
    source = resolve(entry)
    if source is None:
        return None
    if source.suffix.lower() == ".pdf":
        return source
    target = pdf_path(entry)
    if not target.exists():
        CONVERTED.mkdir(exist_ok=True)
        epub = pymupdf.open(source)
        toc = epub.get_toc()
        pdf = pymupdf.open("pdf", epub.convert_to_pdf())
        if toc:
            try:
                pdf.set_toc(toc)
            except Exception:
                pass  # the TOC is optional: search works without it
        pdf.save(target)
    return target


def chapter_for_pages(doc):
    """For each page, the level-1 and level-2 headings it falls under."""
    toc = [e for e in doc.get_toc() if e[0] <= 2 and e[2] > 0]
    result = []
    top, sub, position = "", "", 0
    for page in range(1, doc.page_count + 1):
        while position < len(toc) and toc[position][2] <= page:
            level, title, _ = toc[position]
            title = " ".join(str(title).split())
            if level == 1:
                top, sub = title, ""
            else:
                sub = title
            position += 1
        result.append(" / ".join(part for part in (top, sub) if part))
    return result


def split_page(text):
    """Split page text into chunks of about CHUNK_CHARS at paragraph breaks."""
    paragraphs = [" ".join(p.split()) for p in text.split("\n\n")]
    chunks, current = [], ""
    for paragraph in paragraphs:
        if not paragraph:
            continue
        if current and len(current) + len(paragraph) > CHUNK_CHARS:
            chunks.append(current)
            current = ""
        current = (current + " " + paragraph).strip()
        while len(current) > CHUNK_CHARS * 2:  # a very long paragraph with no breaks
            chunks.append(current[:CHUNK_CHARS])
            current = current[CHUNK_CHARS:]
    if current:
        chunks.append(current)
    return chunks


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    pymupdf.TOOLS.mupdf_display_errors(False)
    rebuild = set(sys.argv[2:]) if len(sys.argv) > 2 and sys.argv[1] == "--rebuild" else set()

    catalog = load_catalog()
    if not catalog:
        sys.exit("catalog.json пуст или отсутствует: положи книги в books/ и запусти kb.py scan --add")

    client = chromadb.PersistentClient(path=str(INDEX))
    collection = client.get_or_create_collection("books")
    model = load_model()

    for entry in catalog:
        book = entry["id"]
        already = collection.get(where={"book": book}, limit=1)["ids"]
        if already and book not in rebuild:
            print(f"{book}: уже в индексе, пропуск")
            continue
        if already:
            collection.delete(where={"book": book})

        path = ensure_pdf(entry)
        if path is None:
            print(f"{book}: ФАЙЛ НЕ НАЙДЕН по подстроке '{entry['match']}' в {BOOKS}")
            continue

        doc = pymupdf.open(path)
        chapters = chapter_for_pages(doc)
        ids, texts, metas = [], [], []
        for number in range(1, doc.page_count + 1):
            page = doc[number - 1]
            text = page.get_text()
            if len(text.strip()) < MIN_PAGE_CHARS:
                continue
            label = page.get_label() or ""
            for position, chunk in enumerate(split_page(text)):
                ids.append(f"{book}:{number}:{position}")
                texts.append(chunk)
                metas.append({
                    "book": book,
                    "level": entry["level"],
                    "lang": entry["lang"],
                    "page": number,
                    "label": label,
                    "chapter": chapters[number - 1],
                })
        if not texts:
            print(f"{book}: в файле нет текстового слоя (скан), пропуск")
            continue

        vectors = model.encode(
            texts, batch_size=16, normalize_embeddings=True, show_progress_bar=False
        )
        for start in range(0, len(ids), 2000):  # ChromaDB limits the size of one insert
            end = start + 2000
            collection.add(
                ids=ids[start:end],
                documents=texts[start:end],
                metadatas=metas[start:end],
                embeddings=vectors[start:end].tolist(),
            )
        print(f"{book}: страниц {doc.page_count}, кусков {len(ids)}")

    print(f"всего кусков в индексе: {collection.count()}")


if __name__ == "__main__":
    main()
