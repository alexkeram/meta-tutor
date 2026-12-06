
<p align="center">
  <img src="../logo.jpg" width="160" alt="MetaTutor">
</p>

<h1 align="center">MetaTutor</h1>

<p align="center">
  Any books. Any skill. One tutor.
</p>


# База знаний

Всё, что относится к книгам и поиску по ним. У папки своё окружение Python (`knowledge-base/.venv`), отдельное от учебного кода (`day_NN/`).

## Что здесь лежит

- `books/` — ваши книги в PDF и EPUB. В git не попадают.
- `catalog.json` — книги, по которым идёт поиск: идентификатор, уровень, язык, темы. Создаётся командой `scan --add`, в git не попадает. Пример — `catalog.example.json`.
- `converted/` — PDF-копии книг из EPUB, чтобы у страниц были постоянные номера. Создаются автоматически.
- `index/` — векторная база ChromaDB. Создаётся `build_index.py`, вручную не править.
- `kb.py` — поиск, оглавление, текст страниц, открытие книги на странице, сверка `books/` с каталогом.
- `build_index.py` — строит индекс по каталогу.
- `launch.py` — то, что запускает `.mcp.json`. Сам ничего не ставит: если окружение готово, запускает `server.py`, если нет — заглушку, которая подсказывает агенту, что сначала нужна настройка.
- `server.py` — MCP-сервер с теми же функциями, что у `kb.py`. Claude Code запускает его сам по `.mcp.json` из корня репозитория и держит модель в памяти, поэтому поиск после первого занимает доли секунды. Через него же читается и меняется `learning-plan.md` (инструменты `get_plan`, `update_plan`, `write_plan`), чтобы занятия в IDE и в чате Claude шли по одному плану. Инструмент `read_code` даёт чату прочитать прототипы из папок `day_*`, только для чтения и только эти папки.
- `pyproject.toml`, `uv.lock` — зависимости.

## Команды

Запускать из корня репозитория.

```
uv sync --project knowledge-base
uv run --project knowledge-base python knowledge-base/kb.py scan --add
uv run --project knowledge-base python knowledge-base/build_index.py
uv run --project knowledge-base python knowledge-base/kb.py search "как работает морфология в OpenCV" --level 1
uv run --project knowledge-base python knowledge-base/kb.py toc pointer-pytorch
uv run --project knowledge-base python knowledge-base/kb.py pages pointer-pytorch 48-51
uv run --project knowledge-base python knowledge-base/kb.py open pointer-pytorch 50 --start "Первые слова отрывка" --stop "Слова, перед которыми остановиться"
```

`open` с `--start` и `--stop` открывает копию книги, где строка начала выделена зелёным, а строка конца — красным. Копия лежит в `converted/_card_*.pdf`, исходный файл не меняется.

Книгам, каталогу и индексу можно выделить другую папку: путь к ней задаёт переменная окружения `METATUTOR_DATA`. План `learning-plan.md` и папки `day_NN/` лежат в папке проекта: по умолчанию это корень репозитория, другую задаёт `METATUTOR_PROJECT`.

## Запись в каталоге

```json
{"id": "pointer-pytorch", "match": "программируем_с_pytorch", "title": "Пойнтер. Программируем с PyTorch", "lang": "ru", "level": 1, "code": "pytorch", "topics": "тензоры, Dataset и DataLoader, цикл обучения"}
```

- `id` — короткое имя латиницей, по нему книгу вызывают в командах.
- `match` — кусок имени файла в нижнем регистре, по которому находится книга в `books/`.
- `level` — 1 вводный, 2 средний, 3 продвинутый. Репетитор начинает с уровня 1.
- `lang` — `ru`, `en` и т. п.
- `code` — на каком языке или фреймворке написан код в книге. Если он не совпадает с вашим стеком, репетитор предупредит, что из книги берём только идею.
- `topics` — о чём книга. Помогает агенту выбрать источник.

`scan --add` заполняет `id`, `match` и `lang` по имени файла и ставит уровень 2. Остальное заполните сами или попросите агента: он посмотрит оглавление через `toc`.

## Как добавить книгу

1. Положить файл в `books/`.
2. `kb.py scan --add` и поправить новую запись в `catalog.json`.
3. `build_index.py`. Уже обработанные книги пропускаются.

Если поменяли уровень или язык у книги, пересоберите её: `build_index.py --rebuild <id>`.

## Ограничения

- Книги-сканы без текстового слоя в индекс не попадают.
- Страницы в PDF, полученных из EPUB, не совпадают со страницами в читалке.
- Без видеокарты NVIDIA индексация идёт на процессоре и занимает заметно больше времени. Поиск работает и на процессоре.
