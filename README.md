
<p align="center">
  <img src="./logo.jpg" width="160" alt="MetaTutor">
</p>

<h1 align="center">MetaTutor</h1>

<p align="center">
  Any books. Any skill. One tutor.
</p>



**English** · [Русский](README.ru.md)

Turn your own library of books into a personal AI tutor that gets you to a working result by the deadline you set.

MetaTutor is a set of skills for [Claude Code](https://claude.com/claude-code) plus a local vector database built from your PDF and EPUB books. You put your books in a folder, open the project in a terminal, set a goal and a deadline, and study with an AI agent. The agent does not retell theory from memory. It finds the right passage in *your* books, opens it at the exact page, gives you a short reading assignment, and then has you apply what you read in code right away. Every day ends with a working prototype.

## Who it's for

- **Interview prep.** You have a job posting, a resume and a date. MetaTutor turns a case from your resume into a prototype in the job's stack, so you can show it, explain it and change it on the spot.
- **Learning a new skill.** You want to learn a technology from good books instead of random tutorials, without reading every book cover to cover.
- **People who drift off deadlines.** If you have ADHD, or simply lose focus on long tasks, the tutor keeps steps under 10 minutes, starts each message with the next action, shows "day 3 of 10" progress, and quietly rebuilds the plan after missed days.
- **Anyone who wants a system.** You set the deadline up front; the tutor fits the plan into it and tells you honestly what does not fit.

## How it works

```
your books (PDF/EPUB)
      │  kb.py scan / build_index.py
      ▼
catalog.json  +  local vector index (ChromaDB, bge-m3 embeddings)
      │  kb.py search / pages / open
      ▼
Claude Code skill  ──►  reading card  ──►  you read  ──►  practice  ──►  check
                            ▲                                            │
                            └──────── learning-plan.md (your progress) ◄─┘
```

- **Search by meaning, across languages.** The multilingual `BAAI/bge-m3` model finds an English passage from a Russian query and the other way round.
- **Levels.** Each book in the catalog has a level (1 introductory, 2 intermediate, 3 advanced). The tutor starts with the easiest source that covers the topic.
- **Reading cards.** Every theory step names a book, a page range, the words to start and stop at, at most three new terms, and one question to answer after reading.
- **Practice right away.** Each short reading is followed by a small coding step that uses it.
- **Progress is saved.** `learning-plan.md` stores your plan, the glossary of terms you have learned, and how much help you need for each skill, so you can continue in a new session.
- **Everything runs locally.** The index and the books stay on your machine.

## Included skill

| Skill | What it does |
|---|---|
| [`metatutor`](.claude/skills/metatutor/SKILL.md) | Teaches a set of skills by the deadline you set, through one hands-on project built a little further each day. It has two modes. **Interview**: rebuild a case from your resume in the job's stack and practise defending it. **Skill**: build a small project you want, or one of the options the tutor suggests. Help goes down as each skill is mastered, and an optional light format keeps steps short for anyone who gets distracted easily. |

The knowledge base does not depend on any skill, so you can add your own to `.claude/skills/` and use the same `kb.py` commands. The skill is written in English, but the tutor talks to you in the language you start in or ask for, and finds passages in books in any language.

## Requirements

- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) (CLI, the extension for VS Code or JetBrains, or the Code tab of the Claude desktop app)
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python 3.12 and all dependencies itself
- Git, only for the template install
- About 6 GB of free disk space for PyTorch and the embedding model, plus the index
- An NVIDIA GPU is recommended. Without one, everything still works on the CPU (or on Apple Silicon through `mps`), but indexing a large library takes much longer.

## Install as a plugin (recommended)

The tutor lives in your own project: your code, the plan and the daily prototypes stay next to each other.

**1. Install the plugin** in Claude Code:

```
/plugin marketplace add alexkeram/meta-tutor
/plugin install metatutor@meta-tutor
```

Restart Claude Code after installing.

**2. Open your project** (any folder, even an empty one) and say:

> Set up the tutor

Claude creates a `.metatutor/` folder in the project and adds it to `.gitignore`, installs the Python environment, tells you where to put your PDF and EPUB books, fills in the catalog, builds the search index and checks that search works. It explains each step and how long it takes. The `metatutor` server switches from setup mode to the full tool set by itself; if Claude still asks you to reconnect it, type `/mcp` and reconnect it.

**3. Start studying**, as in step 5 below. The plan `learning-plan.md` and the `day_NN/` prototypes appear in the project root; you can commit them with your code.

## Install as a template (clone)

Use this if you want the whole repository, for example to change the skill.

**1. Clone the repository**

```bash
git clone https://github.com/alexkeram/meta-tutor.git
cd meta-tutor
```

**2. Add your books**

Copy your PDF and EPUB files into `knowledge-base/books/`. Books are not included in the repository: bring your own. Scanned PDFs without a text layer cannot be searched.

**3. Install the environment**

```bash
uv sync --project knowledge-base
```

**4. Let Claude set up the rest**

Open the project folder in your IDE terminal, run `claude` and say:

> Set up the tutor

Claude adds the books to the catalog, fills in each book's title, level and topics from its table of contents, asks which books to keep for now, builds the search index and checks that search works. It explains each step and how long it takes. The first indexing downloads the embedding model (about 2 GB). If Claude asks you to reconnect the `metatutor` server, type `/mcp` and reconnect it.

<details>
<summary>Manual setup, if you prefer to run the commands yourself</summary>

Add the books to the catalog:

```bash
uv run --project knowledge-base python knowledge-base/kb.py scan --add
```

This creates `knowledge-base/catalog.json` with a draft entry for each book. Fill in `title`, `level`, `lang`, `code` and `topics` for each one, and keep only the books you need right now. `catalog.example.json` shows what finished entries look like.

Build the index:

```bash
uv run --project knowledge-base python knowledge-base/build_index.py
```

The first run downloads the embedding model (about 2 GB). Books already in the index are skipped, so later runs only process new entries.

</details>

**5. Start studying**

In the same session, say what you want and by when, for example:

> I have an interview for a Computer Vision Engineer role in two weeks. Here is the job posting and my resume. Let's prepare.

> I want to learn data analysis with pandas. I have 10 days, 2 hours a day.

> I want to learn PyTorch in three weeks, an hour a day. I get distracted easily, so keep the steps short.

The skill starts on its own when your request matches it. You can also name it directly: `/metatutor`. To continue later, just say *"Let's continue"*: the agent reads `learning-plan.md` and picks up where you stopped.

## Knowledge base commands

Run them from the repository root.

| Command | What it does |
|---|---|
| `kb.py search "query" --level 1` | Passages that match the query by meaning. Filters: `--level N`, `--book ID`, `--lang ru`, `-k N` |
| `kb.py toc ID` | The book's table of contents with PDF pages |
| `kb.py pages ID 48-51` | The text of the given PDF pages |
| `kb.py open ID 50 [--start TEXT] [--stop TEXT]` | Open the book in the browser at that page; the lines with the start and stop phrases are highlighted green and red |
| `kb.py scan [--add]` | List books not in the catalog yet; `--add` creates draft entries for them |
| `build_index.py [--rebuild ID]` | Index new catalog entries, or reindex one book |

Each command starts with `uv run --project knowledge-base python knowledge-base/`. You rarely need to type them yourself, because the agent runs them for you. More details are in [knowledge-base/README.md](knowledge-base/README.md) (in Russian).

## Project layout

With the plugin, your project gets `.metatutor/` (books, catalog, index, Python environment; not committed), `learning-plan.md` and `day_NN/`. In the cloned template:

```
.claude/skills/              skills for Claude Code
knowledge-base/
  books/                     your books (not committed)
  catalog.json               which books are searchable (created by scan, not committed)
  catalog.example.json       example entries
  kb.py, build_index.py      search and indexing
  converted/, index/         generated files (not committed)
learning-plan.md, day_NN/    your progress and daily prototypes (created during study, not committed)
```

## Notes

- **Page numbers.** An EPUB is converted to PDF once, so it has fixed page numbers. These will not match the pages in your e-reader, so use the PDF the tutor opens for you.
- **Other agents.** The skills are plain Markdown files. Cursor, Codex CLI or Gemini CLI can follow them if you point the agent to `SKILL.md`, but only Claude Code has been tested.
- **Changing a book's level.** After editing `level` or `lang` in the catalog, run `build_index.py --rebuild <id>` so the search filters see the change.

## License

[MIT](LICENSE)
