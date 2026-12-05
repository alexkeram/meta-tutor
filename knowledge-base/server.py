"""MCP server over the knowledge base: search, table of contents, page text, opening a book.

Claude Code starts it from .mcp.json at the repo root. Manual start from the repo root:

    uv run --project knowledge-base python knowledge-base/server.py

It speaks MCP over stdio, so nothing may print to stdout. The embedding model loads on the
first search and stays in memory for the whole session. Indexing stays in build_index.py:
it takes too long for a tool call.
"""

import threading
from contextlib import contextmanager

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import kb

MAX_PAGES = 8  # pages per call, so one read does not flood the context

server = MCPServer(
    "metatutor",
    log_level="WARNING",  # INFO logs every Hugging Face HTTP request
    instructions=(
        "Search the user's books and read exact pages for reading cards. "
        "Assign pages only after reading them with `pages` in this session."
    ),
)
model_lock = threading.Lock()  # tools run in worker threads; load the model only once


@contextmanager
def kb_errors():
    # The server hides the text of unexpected exceptions; KBError is meant for the agent.
    try:
        yield
    except kb.KBError as error:
        raise ToolError(str(error)) from None


@server.tool()
def list_books() -> list[dict]:
    """Books in the catalog: id, title, level (1 intro, 2 intermediate, 3 advanced), lang, code, topics.

    Call once per session.
    """
    return [{key: value for key, value in entry.items() if key != "match"} for entry in kb.load_catalog()]


@server.tool()
def search(query: str, level: int | None = None, book: str | None = None,
           lang: str | None = None, k: int = 5) -> list[dict]:
    """Passages that match the query by meaning, closest first. The query may be Russian or English.

    level: only books with level <= N. book: one book id. lang: "ru" or "en". k: number of passages.
    Each hit has the PDF page, the printed page label (if any), the chapter and a similarity score.
    """
    with model_lock:
        kb.load_model()
    with kb_errors():
        return kb.search(query, level, book, lang, k)


@server.tool()
def toc(book: str, depth: int = 2) -> list[dict]:
    """Table of contents of a book with PDF pages. Empty if the file has none: use search then.

    If fewer than 3 entries fit within depth, deeper levels are added until at least 3 fit.
    """
    with kb_errors():
        return kb.toc(book, depth)


@server.tool()
def pages(book: str, range: str) -> list[dict]:
    """Text of PDF pages, for example range "48-51" or "50". At most 8 pages per call."""
    with kb_errors():
        first, last = kb.parse_range(range)
        if last - first + 1 > MAX_PAGES:
            raise ToolError(f"не больше {MAX_PAGES} страниц за вызов, запрошено {last - first + 1}")
        return kb.pages(book, first, last)


@server.tool()
def open_page(book: str, page: int, start: str | None = None, stop: str | None = None) -> str:
    """Open the book in the user's browser at a PDF page.

    start: a short phrase from the line where reading starts, marked green (searched on this page).
    stop: a short phrase from the line to stop before, marked red (searched up to 15 pages on).
    Copy the phrases exactly from the text returned by `pages`.
    """
    with kb_errors():
        title, url, notes = kb.open_page(book, page, start, stop)
    return "\n".join([f"открыто: {title}, PDF с. {page}", url, *notes])


if __name__ == "__main__":
    server.run()
