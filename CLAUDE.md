# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

MetaTutor is a public template. A user drops their own books into `knowledge-base/books/`, indexes them, and studies with Claude through project skills. It has two parts:

- `.claude/skills/metatutor/` — the tutoring skill. It teaches a set of skills by a deadline the user sets, through one project rebuilt as a self-contained prototype each day, with help reduced skill by skill. It has two modes: interview (rebuild a resume case in the job's stack) and skill (a project the user wants). `references/focus.md` covers the deadline, missed days and an opt-in light format for users who lose focus easily. `SKILL.md` is the entry point and links to `references/*.md`. `evals/scenarios.md` is only needed when changing the skill itself.
- `knowledge-base/` — semantic search over the books listed in `catalog.json`. Skills use it to give the user "reading cards" that point to exact book pages instead of retelling theory.

The skill text and `knowledge-base/README.md` are in Russian. Code comments and docstrings are in English only; messages the code prints for the user stay in Russian. Answer the user in the language they write in.

Books, `catalog.json`, `converted/`, `index/`, `learning-plan.md` (and its `.bak`) and `day_*/` are user-specific and are gitignored. Never commit them.

`README.md` (English) and `README.ru.md` (Russian) are the same document in two languages: when you change one, update the other. `TECH_DEBT.md` lists deferred work in the recommended order; read it before changing the architecture.

## Commands

Run from the repo root. `knowledge-base` has its own uv environment (Python 3.12; CUDA torch from the `pytorch-cu130` index on Windows and Linux, PyPI torch on macOS).

```
uv sync --project knowledge-base
uv run --project knowledge-base python knowledge-base/kb.py scan [--add]
uv run --project knowledge-base python knowledge-base/build_index.py [--rebuild <book-id>]
uv run --project knowledge-base python knowledge-base/kb.py search "query" --level 1 [--book ID] [--lang ru] [-k 5] [--chars 350]
uv run --project knowledge-base python knowledge-base/kb.py toc <book-id> [--depth 2]
uv run --project knowledge-base python knowledge-base/kb.py pages <book-id> 48-51
uv run --project knowledge-base python knowledge-base/kb.py open <book-id> 50 [--start "phrase"] [--stop "phrase"]
uv run --project knowledge-base python knowledge-base/server.py   # MCP server
uv run --no-project --quiet --python 3.12 knowledge-base/launch.py   # what .mcp.json runs: server.py or a setup stub
```

`--chars` sets how many characters of each hit `search` prints. `open` opens the book's PDF at the given page in Chrome if it is installed, otherwise in the default browser, and prints the URL either way. With `--start`/`--stop` it opens a copy, `converted/_card_<hash>.pdf`, where the line containing the start phrase is highlighted green and the line containing the stop phrase red (searched up to 15 pages on, below the start line). Matching is per line, case-insensitive, with ligatures expanded, so a phrase must not span a line break. One copy per argument set: Windows keeps a PDF open in the browser locked, so a locked identical copy is reused and older copies are removed when free.

There is no test suite, linter or build step.

## Filling the catalog for a user

`scan --add` appends draft entries: `id`, `match` and `lang` are guessed from the filename, `level` is 2, and `title`, `code` and `topics` are left for later. When the user asks you to fill the catalog, check each book with `toc` (and `pages` when the table of contents is missing), then set:

- a real `title`
- `level`: 1 intro, 2 intermediate, 3 advanced
- `lang`
- `code`: the language or framework the book's code uses
- `topics`: concrete subjects, not marketing text

Remove entries the user does not need right now, then run `build_index.py`. `catalog.example.json` shows the expected quality.

## Knowledge-base architecture

- `kb.py` holds the shared helpers (`load_catalog`, `save_catalog`, `resolve`, `pdf_path`, `load_model`) and the data functions `search`, `toc`, `pages`, `open_page`. They return data and raise `KBError`; the `command_*` functions only print. `build_index.py` and `server.py` import from `kb.py`.
- `launch.py` is what `.mcp.json` starts. It uses only the standard library and installs nothing: if the environment (`UV_PROJECT_ENVIRONMENT`, default `knowledge-base/.venv`) has the server's modules, it runs `server.py` with that Python; otherwise it serves a stub MCP server with one tool, `setup_status`, that tells the agent to set the tutor up first. This is needed because Claude Code starts MCP servers with the session, and `uv run` on `server.py` would first install torch and time out.
- `server.py` is the MCP server (stdio, `mcp` 2.x `MCPServer`; `FastMCP` no longer exists there). Tools: `list_books`, `search`, `toc`, `pages` (at most 8 pages per call), `open_page`, and for the shared learning plan `get_plan`, `update_plan` (exact-once old→new edits, all or nothing) and `write_plan` (whole file, previous version kept as `learning-plan.md.bak`), plus `read_code` (read only: lists or reads files inside `day_*/` next to the plan, nothing else is reachable, at most 200 KB per file), so a chat without the project folder sees the user's prototypes. The server instructions tell the agent to call `get_plan` at the start of a study session and to read a file with `read_code` before giving code for it. Nothing may print to stdout. Sync tools run in worker threads, so the model load is behind a lock; the model is cached by `load_model` and stays loaded for the session. A `KBError` must be re-raised as `ToolError`, otherwise the server hides its text from the agent. Indexing and `scan` are deliberately not tools.
- `METATUTOR_DATA` moves `books/`, `catalog.json`, `converted/`, `index/` and `learning-plan.md` to another folder; by default the first four live in `knowledge-base/` and the plan at the repo root. `kb.PLAN` is resolved from the location of `kb.py`, not the working directory, so a server started by Claude Desktop finds the same plan. Plan writes keep the file's line ends (CRLF or LF), since the IDE may edit the same file.
- `kb.py` sets `DISABLE_SAFETENSORS_CONVERSION=1` before importing transformers. Do not remove it: bge-m3 ships only `.bin` weights, and without this setting transformers downloads a safetensors copy in the background, so the process does not exit until that download finishes.
- `match` is a lowercase substring of the filename. Filenames are NFC-normalized because files copied from a Mac store й/ё in decomposed form.
- A PDF book is used as is. An EPUB is converted once to `converted/<id>.pdf` so page numbers stay fixed, which means they won't match the user's e-reader.
- Indexing:
  - Pages under 150 characters are skipped.
  - Each page is split at paragraph breaks into chunks of about 1200 characters.
  - Chunks are embedded with `BAAI/bge-m3` (multilingual, so a Russian query finds English text). It runs on CUDA in fp16 if available, otherwise on mps or the CPU.
  - Chunks are stored in the ChromaDB collection `books` with IDs `book:page:pos` and metadata `book, level, lang, page, label (printed page), chapter`. Search filters on this metadata.
- Books already in the index are skipped. After you change `level` or `lang` in the catalog, rebuild that book. Never edit `index/` by hand.

## Rules from the skill that affect how you work here

- Session state lives in `learning-plan.md` at the project root (the format is in `references/state-template.md`). Read it before planning, and update it after each confirmed micro-cycle. Its glossary of learned terms limits which words and code constructs you may use: at most 3 new terms per micro-cycle.
- Daily prototypes go in separate `day_NN/` folders. A day's folder must not import study modules from earlier days, because rebuilding them is the repetition the method depends on.
- Assign book pages only after reading them with `kb.py pages` in the current session. Use one search per micro-cycle.
- Keep study code minimal. By default, no config layers, CLI wrappers, Pydantic, retry/fallback, CI or test frameworks.
