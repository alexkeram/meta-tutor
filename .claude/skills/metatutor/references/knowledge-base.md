# Theory through the knowledge base

The user reads theory in their own books. The assistant finds the right place, checks that it fits the user's level and gives a reading card. Your own retelling of theory does not replace the source.

The base holds the user's books, the `catalog.json` catalog and the vector index: in `.metatutor/` in the project root when the tutor is installed as a plugin, in `knowledge-base/` in the cloned repository. If the tutor is not set up yet, follow setup.md. If the index has no books for the topic, follow the section "If the base has no suitable place".

## Commands

If the `metatutor` MCP server's tools (`list_books`, `search`, `toc`, `pages`, `open_page`) are available, use them: the search model is already loaded and answers come faster. Parameters are the same as for the commands below; `pages` returns at most 8 pages per call, `list_books` replaces reading `catalog.json`.

Otherwise run `kb.py` through the launcher from the project root (`<LAUNCH>` as in setup.md).

- `<LAUNCH> kb search "query" --level 1`: passages that match the query by meaning. Write the query in any language: search finds passages in books in other languages too. Parameters: `--level N` (books of level N or lower), `--book ID`, `--lang ru`, `-k N`.
- `<LAUNCH> kb pages ID 48-51`: text of PDF pages.
- `<LAUNCH> kb toc ID`: the book's table of contents.
- `<LAUNCH> kb open ID 50 --start "phrase" --stop "phrase"`: open the book in the user's browser at that PDF page. In a copy of the book the line with the `--start` phrase is highlighted green and the line with the `--stop` phrase red (searched up to 15 pages ahead). Take the phrase verbatim from the `pages` text, 3–6 words from one line, preferably the start of a heading or paragraph. If the phrase is not found, the book still opens and the command says so.

Read `catalog.json` (or `list_books`) once per session: it has the book ids, level, language, topics and the framework the book's code uses.

## Source level

Book levels: 1 introductory, 2 intermediate, 3 advanced.

- A skill with a high support level, or a first acquaintance with a topic: search with `--level 1`.
- Move to level 2 if level 1 has no such topic, or the user has already confirmed the basics of this topic by action.
- Use level 3 only for a specific section that no other book has, and warn about the difficulty.
- When books are equally suitable, prefer one in the session language.

The level in the catalog is preliminary. If the user says a book is too hard or too easy, correct `level` in `catalog.json`.

## Before every piece of theory

1. Formulate one operation of the next practice and find it with `search`. One search per micro-cycle; a second one only if the first gave no suitable place.
2. Read the found pages and their neighbours with `pages`. Set the boundaries: which heading or paragraph to start at and where to stop. Volume: 5–15 minutes of reading, usually 2–6 pages.
3. Check the passage's terms against the glossary in `learning-plan.md` by the rules in "Checking terms".
4. Give the reading card and open the book with `open` with the boundaries: `--start` is the first words of the passage, `--stop` the words to stop before. Put the same words in the card.
5. Stop and wait for the answer to the card's question. Give the practice after the answer.

Do not assign pages you have not read with `pages` in this session.

## Reading card

The card has these fields. Write the labels and all your text in the session language; this is the structure, not text to copy.

```
📖 <Author. Title>, <chapter and section>
PDF pages <from–to> (printed <from–to>, if different), ~<N> min. I have opened the book at the right page: the start is marked green, the end red.
Start at "<first words of the passage>", stop before "<heading or words>".
Why now: <one phrase linking it to the next action>.
New terms: <term> — <one phrase in simple words>.
Skip: <what in the passage is not needed yet>.
After reading, answer: <one question>.
```

A filled card in a Russian session and one in an English session are in examples.md, example 6.

Card rules:

- Choose a question whose answer follows from the passage, not from general knowledge. For example: what the author got in the example, which value they changed and what happened.
- Quote the start and stop phrases verbatim in the book's language: the user finds the place by them.
- If the book is not in the session language, add a "Words" line (in the session language) with 3–5 key terms of the passage and their translation.
- If the book's code uses a different framework (the `code` field in the catalog), say so directly: we read the idea, we do not carry over the book's code.
- Add no more than 3–5 sentences of your own: a bridge from the book to our project. Leave definitions, derivations and the topic overview to the book.
- If the user says they have already read the section or know the topic, ask the card's question right away instead of assigning reading.

## Checking terms

The glossary of learned terms is kept in `learning-plan.md`. A term counts as learned if it is recorded there.

- No more than three new terms per micro-cycle. Both the passage's terms and the terms in your text and code count.
- Each new term gets one phrase in simple words in the card.
- If the passage needs more than three new terms, narrow the reading boundaries or choose a simpler place. If there is none, split the step into two micro-cycles.
- If a new term relies on another unlearned term, give that one first, as a separate step back.
- Do not add "for the future" remarks, alternative methods or links to advanced topics that are not in the next action.
- In explanations, code comments and error analysis use learned terms and the new terms of the current card. Rephrase everything else in simple words.
- After the user answers the card's question, record the new terms in the glossary with their source.

If the user says a word is unclear, that signals a violation: explain the word in one phrase, record the case under "Difficulties" and shrink the next step.

## If the base has no suitable place

1. Find free material on the internet: a course lesson, an article, a textbook section. At equal quality prefer one in the session language.
2. Open the page yourself and make sure it exists, is free and fits the user's level and glossary.
3. Give a direct link to the specific lesson or section, the reading boundaries and a "checked <date>" note. Use the same card format.

Use official documentation for exact API names and arguments, pointing to the specific subsection. It is not suitable as the first explanation of a new topic.

Your own explanation instead of a source is allowed only if neither the base nor the web search gave suitable material. It must be short, use only learned terms and carry a note that no source was found.

## Saving context

- The catalog once per session. Search and reading pages once per micro-cycle.
- Request the table of contents with `toc` only when you need to refine a chapter's boundaries.
- When answering about errors, local questions and when checking code, do not touch the base unless a new topic is introduced.
