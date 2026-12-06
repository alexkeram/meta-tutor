"""MCP server over the knowledge base: search, table of contents, page text, opening a book,
and the shared learning plan (learning-plan.md), so the IDE and the chat see the same progress.

Claude Code starts it through launch.py (.mcp.json at the repo root, also the plugin's).
Manual start from the repo root:

    uv run --project knowledge-base python knowledge-base/server.py

It speaks MCP over stdio, so nothing may print to stdout. The embedding model loads on the
first search and stays in memory for the whole session. Indexing stays in build_index.py:
it takes too long for a tool call.
"""

import threading
from contextlib import contextmanager
from pathlib import Path
from typing import TypedDict

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

import kb

LAUNCH = f'uv run --no-project --quiet --python 3.12 "{(Path(__file__).resolve().parent / "launch.py").as_posix()}"'
MAX_PAGES = 8  # pages per call, so one read does not flood the context

server = MCPServer(
    "metatutor",
    log_level="WARNING",  # INFO logs every Hugging Face HTTP request
    instructions=(
        "Search the user's books and read exact pages for reading cards. "
        "Assign pages only after reading them with `pages` in this session. "
        "The learning plan is shared between the IDE and the chat: read and change it "
        "only with get_plan, update_plan and write_plan. When the user starts or continues "
        "a study session, even with one word like 'continue' in any language, call get_plan first. "
        "Before giving code for a file in day_NN/, read the user's version with read_code. "
        "Talk to the user only in the language they started in or asked for, including short "
        "notes between tool calls; books may be in any language and search works across languages. "
        f"To add books later: the user copies them into {kb.BOOKS}, then run `{LAUNCH} kb scan --add`, "
        f"fill in the new catalog entries (the metatutor skill's references/setup.md) and run `{LAUNCH} index`."
    ),
)
model_lock = threading.Lock()  # tools run in worker threads; load the model only once
plan_lock = threading.Lock()   # one plan write at a time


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
            raise ToolError(f"at most {MAX_PAGES} pages per call, requested {last - first + 1}")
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
    return "\n".join([f"opened: {title}, PDF p. {page}", url, *notes])


@server.tool()
def read_code(path: str | None = None) -> list[dict] | str:
    """The user's daily prototypes in the day_NN/ folders, read only.

    Without path: the list of files with sizes. With path (as listed, e.g. "day_01/main.py"):
    the file's text. Read the user's current code before giving code for an existing file.
    """
    with kb_errors():
        return kb.list_code() if path is None else kb.read_code(path)


class PlanEdit(TypedDict):
    old: str  # exact text from get_plan; must occur once
    new: str  # replacement; empty deletes old


@server.tool()
def get_plan() -> str:
    """The learning plan, learning-plan.md: goal, deadline, core skills, reading plan, glossary,
    skill levels and the current step. Read it at the start of a session, before planning.
    """
    with kb_errors():
        return kb.read_plan()


@server.tool()
def update_plan(edits: list[PlanEdit]) -> str:
    """Change parts of the learning plan: each edit replaces old with new, in order.

    Each old must occur exactly once in the plan as it stands when that edit is applied;
    if any edit fails, nothing is written. Use after each confirmed micro-cycle.
    """
    with kb_errors(), plan_lock:
        kb.edit_plan([(edit["old"], edit["new"]) for edit in edits])
    return f"plan updated: {len(edits)} edits"


@server.tool()
def write_plan(content: str) -> str:
    """Create the learning plan or replace it whole (format: state-template.md).

    The previous version is kept as learning-plan.md.bak. For small changes use update_plan.
    """
    with kb_errors(), plan_lock:
        kb.write_plan(content)
    return f"plan written: {kb.PLAN}"


if __name__ == "__main__":
    server.run()
