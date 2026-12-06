# Setting up the tutor

Use this when the user asks to set up the tutor ("настрой тьютора", "set up the tutor"), when the `metatutor` MCP server offers only `setup_status`, or when the user wants to add books. Talk to the user in the session language. Before each long step say what it does and roughly how long it takes.

## The launcher

All commands go through one launcher, run from the project root:

```
uv run --no-project --quiet --python 3.12 "<path>/knowledge-base/launch.py" <command>
```

Below it is written as `<LAUNCH>`. Take the exact command from the text of `setup_status` or from the `metatutor` server instructions: they contain the full path. In the cloned MetaTutor repository the path is simply `knowledge-base/launch.py`.

Commands: `setup` (books folder and Python environment), `kb ARGS` (any `kb.py` command, e.g. `kb scan --add`, `kb toc ID`), `index` (build the search index; `index --rebuild ID` rebuilds one book).

Where things live:

- Installed as a plugin: books, catalog, index and the environment in `<project>/.metatutor/` (setup adds it to the project's `.gitignore`); `learning-plan.md` and `day_NN/` in the project root.
- Cloned repository: the same data in `knowledge-base/`.

If `uv` is not installed, the MCP server cannot start at all. Give the user the install command for their system from the uv documentation (Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`; macOS and Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`), ask them to restart Claude Code afterwards and stop.

## First setup

1. Tell the user the plan in two or three lines: install the environment (several minutes), add the books, fill in the catalog, build the index (the first run downloads a 2 GB model; the time grows with the number of books and is much longer without an NVIDIA GPU).
2. Run `<LAUNCH> setup` in the background. It creates the books folder and installs PyTorch and the other libraries.
3. While it runs, give the user the full path of the books folder (`setup_status` and `setup` print it) and ask them to copy their PDF and EPUB books there and say when done. Scanned PDFs without a text layer cannot be searched.
4. When the books are there and setup has finished, run `<LAUNCH> kb scan --add`. It adds a draft catalog entry for each new book.
5. Fill in the catalog (next section). Show the user the list with levels and topics and ask which books to keep for now; remove the other entries.
6. Run `<LAUNCH> index` in the background.
7. If the session started before the environment existed, the server began as the setup stub. A few seconds after `setup` finishes it switches to the full server by itself and the `metatutor` tools appear (`search`, `pages`, `get_plan` and others); do not ask the user to reconnect. Only if they are still missing when the index is built, ask the user to reconnect it (`/mcp`, then `metatutor`, then reconnect).
8. Check one search on a topic from the catalog. Then say setup is done and how to start: name what they want to learn and by when.

## Filling the catalog

`scan --add` appends draft entries: `id`, `match` and `lang` are guessed from the filename, `level` is 2, and `title`, `code` and `topics` are empty. Check each book with `<LAUNCH> kb toc ID` (and `<LAUNCH> kb pages ID 1-4` when the table of contents is missing), then set:

- a real `title`;
- `level`: 1 introductory, 2 intermediate, 3 advanced;
- `lang`: the book's language;
- `code`: the language or framework the book's code uses;
- `topics`: concrete subjects, not marketing text.

`catalog.example.json` next to the launcher shows the expected quality. Edit `catalog.json` in the data folder directly; keep it valid JSON.

## Later changes

- New books: the user copies them into the books folder, then `<LAUNCH> kb scan --add`, fill in the new entries, `<LAUNCH> index`. Books already indexed are skipped. If the new books do not show up in search, ask the user to reconnect the server with `/mcp`.
- After changing `level` or `lang` of a book: `<LAUNCH> index --rebuild ID`.
- Never edit the `index/` folder by hand.
