# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

MetaTutor is a personal tutor for Claude Code that teaches from the user's own books. It installs in two ways: as a Claude Code plugin (this repo is also its marketplace: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`), or as a cloned template where books go into `knowledge-base/books/`. It has two parts:

- `.claude/skills/metatutor/` — the tutoring skill. It teaches a set of skills by a deadline the user sets, through one project rebuilt as a self-contained prototype each day, with help reduced skill by skill. It has two modes: interview (rebuild a resume case in the job's stack) and skill (a project the user wants). `references/focus.md` covers the deadline, missed days and an opt-in light format for users who lose focus easily. `SKILL.md` is the entry point and links to `references/*.md`. `evals/scenarios.md` is only needed when changing the skill itself.
- `knowledge-base/` — semantic search over the books listed in `catalog.json`. Skills use it to give the user "reading cards" that point to exact book pages instead of retelling theory.

The skill (`SKILL.md`, `references/`, `evals/`) is in English; it opens with a session-language rule so that the English instructions do not leak into a Russian session. Eval requests stay in the language a user would type. `knowledge-base/README.md` is in Russian. Everything in the code is in English: comments, docstrings, CLI output, error messages, MCP tool results and descriptions, and config comments (`.gitignore`, `pyproject.toml`). The agent relays them to the user in the session language. Cyrillic stays only where the code needs it (transliteration in `scan`). Talk to the user in the language they started in or asked for: answers, notes between tool calls, setup progress and questions alike. Only searching and reading books may use other languages.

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
uv run --no-project --quiet --python 3.12 knowledge-base/launch.py setup | kb ARGS | index ARGS
claude plugin validate .
```

The `launch.py` subcommands are what the skill uses: `setup` creates the books folder and runs `uv sync --frozen` into the right environment, `kb` and `index` run `kb.py` and `build_index.py` with that environment's Python. They work in any shell, so the agent never sets environment variables itself.

`--chars` sets how many characters of each hit `search` prints. `open` opens the book's PDF at the given page in Chrome if it is installed, otherwise in the default browser, and prints the URL either way. With `--start`/`--stop` it opens a copy, `converted/_card_<hash>.pdf`, where the line containing the start phrase is highlighted green and the line containing the stop phrase red (searched up to 15 pages on, below the start line). Matching is per line, case-insensitive, with ligatures expanded, so a phrase must not span a line break. One copy per argument set: Windows keeps a PDF open in the browser locked, so a locked identical copy is reused and older copies are removed when free.

There is no test suite, linter or build step.

## Setup and the catalog

First setup ("настрой тьютора"), adding books and filling the catalog are described for the agent in the skill: `.claude/skills/metatutor/references/setup.md`. It is there, not here, because a plugin user's project does not get this file. In this repo the launcher is `knowledge-base/launch.py` and the data folder is `knowledge-base/`.

## Plugin

- The plugin root is the repo root. `plugin.json` points `skills` at `.claude/skills/`. The MCP server comes from the root `.mcp.json`, which a plugin also loads; its path `${CLAUDE_PLUGIN_ROOT:-.}/knowledge-base/launch.py` resolves to the plugin copy in a plugin and to `./` in this repo (`CLAUDE_PLUGIN_ROOT` is set only for plugin servers). Do not add `mcpServers` to `plugin.json`: the plugin would then start two servers.
- Inside a plugin's MCP server: the working dir and `CLAUDE_PROJECT_DIR` are the user's project root, `CLAUDE_PLUGIN_ROOT` is the plugin folder, `CLAUDE_PLUGIN_DATA` is one folder per plugin shared by all projects (unused).
- Enabling the plugin while this repo is the open project starts two `metatutor` servers and shows the skill twice. Test the plugin in another folder (install with `--scope local` there, or `claude --plugin-dir`).

## Knowledge-base architecture

- `kb.py` holds the shared helpers (`load_catalog`, `save_catalog`, `resolve`, `pdf_path`, `load_model`) and the data functions `search`, `toc`, `pages`, `open_page`. They return data and raise `KBError`; the `command_*` functions only print. `build_index.py` and `server.py` import from `kb.py`.
- `launch.py` is what `.mcp.json` starts. It uses only the standard library and installs nothing on start: if the environment has the server's modules, it runs `server.py` with that Python; otherwise it serves a stub MCP server with one tool, `setup_status`, whose text gives the exact setup commands with absolute paths. When `setup` has finished (it writes `.venv/.metatutor-ready` after `uv sync`), the stub starts `server.py` itself, repeats the client's `initialize` to it, relays messages both ways from then on and sends `notifications/tools/list_changed`, so the user does not reconnect the server. Any subprocess the stub starts must not inherit its stdin: on Windows a child sharing the pipe the stub is reading fails and takes the stub down. This is needed because Claude Code starts MCP servers with the session, and `uv run` on `server.py` would first install torch and time out. It picks the layout by where it is: if its repo is the open project (`METATUTOR_PROJECT`, else `CLAUDE_PROJECT_DIR`, else the working dir), data and `.venv` are in `knowledge-base/`; otherwise (plugin) in `<project>/.metatutor/`, and `setup` adds `.metatutor/` to the project's `.gitignore`. It passes `METATUTOR_PROJECT` and `METATUTOR_DATA` to every child.
- `server.py` is the MCP server (stdio, `mcp` 2.x `MCPServer`; `FastMCP` no longer exists there). Tools: `list_books`, `search`, `toc`, `pages` (at most 8 pages per call), `open_page`, and for the shared learning plan `get_plan`, `update_plan` (exact-once old→new edits, all or nothing) and `write_plan` (whole file, previous version kept as `learning-plan.md.bak`), plus `read_code` (read only: lists or reads files inside `day_*/` next to the plan, nothing else is reachable, at most 200 KB per file), so a chat without the project folder sees the user's prototypes. The server instructions tell the agent to call `get_plan` at the start of a study session and to read a file with `read_code` before giving code for it. Nothing may print to stdout. Sync tools run in worker threads, so the model load is behind a lock; the model is cached by `load_model` and stays loaded for the session. A `KBError` must be re-raised as `ToolError`, otherwise the server hides its text from the agent. Indexing and `scan` are deliberately not tools.
- `METATUTOR_DATA` moves `books/`, `catalog.json`, `converted/` and `index/` to another folder (default `knowledge-base/`). `METATUTOR_PROJECT` is the user's project folder with `learning-plan.md` and `day_NN/` (default the repo root, resolved from the location of `kb.py`, not the working directory, so a server started by Claude Desktop finds the same plan). `launch.py` sets both for the plugin layout. Plan writes keep the file's line ends (CRLF or LF), since the IDE may edit the same file.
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
- Assign book pages only after reading them with `pages` in the current session. Use one search per micro-cycle.
- Keep study code minimal. By default, no config layers, CLI wrappers, Pydantic, retry/fallback, CI or test frameworks.
