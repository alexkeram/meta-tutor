# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

MetaTutor is a public template. A user drops their own books into `knowledge-base/books/`, indexes them, and studies with Claude through project skills. It has two parts:

- `.claude/skills/metatutor/` — the tutoring skill. It teaches a set of skills by a deadline the user sets, through one project rebuilt as a self-contained prototype each day, with help reduced skill by skill. It has two modes: interview (rebuild a resume case in the job's stack) and skill (a project the user wants). `references/focus.md` covers the deadline, missed days and an opt-in light format for users who lose focus easily. `SKILL.md` is the entry point and links to `references/*.md`. `evals/scenarios.md` is only needed when changing the skill itself.
- `knowledge-base/` — semantic search over the books listed in `catalog.json`. Skills use it to give the user "reading cards" that point to exact book pages instead of retelling theory.

The skill text, `knowledge-base/README.md` and code comments are in Russian. Answer the user in the language they write in.

Books, `catalog.json`, `converted/`, `index/`, `learning-plan.md` and `day_*/` are user-specific and are gitignored. Never commit them.

## Commands

Run from the repo root. `knowledge-base` has its own uv environment (Python 3.12; CUDA torch from the `pytorch-cu130` index on Windows and Linux, PyPI torch on macOS).

```
uv sync --project knowledge-base
uv run --project knowledge-base python knowledge-base/kb.py scan [--add]
uv run --project knowledge-base python knowledge-base/build_index.py [--rebuild <book-id>]
uv run --project knowledge-base python knowledge-base/kb.py search "query" --level 1 [--book ID] [--lang ru] [-k 5]
uv run --project knowledge-base python knowledge-base/kb.py toc <book-id> [--depth 2]
uv run --project knowledge-base python knowledge-base/kb.py pages <book-id> 48-51
uv run --project knowledge-base python knowledge-base/kb.py open <book-id> 50
```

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

- `kb.py` holds the shared helpers (`load_catalog`, `save_catalog`, `resolve`, `pdf_path`, `load_model`), and `build_index.py` imports them.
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
