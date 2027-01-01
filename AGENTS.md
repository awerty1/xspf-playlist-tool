# AGENTS.md

## О проекте
Консольная утилита для диагностики и ремонта XSPF-плейлистов (VLC):
анализ битых путей, простая/умная замена путей, сравнение двух плейлистов,
создание плейлиста из различий, объединение плейлистов.
Интерфейс — интерактивное меню в консоли, язык сообщений — русский.

## Стек и окружение
- Python 3.11+ (проверено на 3.12 и 3.13, CI гоняет 3.11–3.13 на Ubuntu, Windows и macOS).
- Runtime-зависимостей нет — только стандартная библиотека.
- Тесты: pytest (`requirements.txt`). Сборка exe: PyInstaller (`main.spec`).
- Виртуальное окружение: `.venv/` (в git не попадает, на каждой машине создаётся заново).
  Папки вида `FF.venv/` — локальный мусор, игнорируются.

## Команды
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q                 # все тесты
python main.py            # запуск утилиты
```

## Карта кода
| Файл | Назначение |
|---|---|
| `main.py` | CLI-подкоманды (argparse), старый запуск с плейлистами, меню и цикл выбора (0–9) |
| `ui.py` | Вывод в консоль, меню, таблицы, ввод (через `console.py` и `i18n.py`) |
| `console.py` | Семантическая палитра цветов, ASCII-маркеры, автоотключение цветов (TTY/`NO_COLOR`) |
| `i18n.py` | Локализация `en`/`ru` (по умолчанию `en`), `t()`, `set_language()` |
| `playlist_analyzer.py` | 6 операций: analyze, replace_simple, replace_smart, diff, create_from_diff, merge |
| `utils.py` | Чтение/запись XSPF, `PlaylistPath`, `clean_file_path`, поиск файлов, `Statistics` |
| `config_manager.py` | `ConfigManager`, `config.ini` рядом с exe/скриптом, нормализация путей, `get_display_path()` |
| `config.py` | Геттеры путей из конфига (тонкая обёртка над `config_manager`) |
| `styling_constants.py` | Константы вывода, оформления и `APP_VERSION` |
| `tests/` | pytest-тесты; реальные файлы не трогают (`tmp_path` + `monkeypatch`) |
| `config_example.ini` | Шаблон конфигурации для документации |
| `TASKS.md` | Бэклог задач и критерии готовности |

## Правила для агентов
- Не коммитить: `.venv/`, `FF.venv/`, `config.ini`, `build/`, `dist/`, отчёты в `broken_links/`,
  содержимое `playlists/`, `playlists_edited/`, `__pycache__/`, `.pytest_cache/`, `.idea/`,
  папку `playlists 4 diploma/`.
- В коде, документации и коммитах не должно быть личных путей и имён пользователя.
- Новые сообщения пользователю — через `ui.*`, на русском. Существующий вывод не менять без необходимости.
- В новом коде — только явные импорты (никаких `from ... import *`), type hints, PEP 8.
- Публичные функции `playlist_analyzer` сохраняют имена и сигнатуры: их вызывают из `main.py`
  и мокают в тестах. Меняешь поведение — обнови тесты.
- Тесты не должны писать в реальные каталоги проекта. Пути подменяются через
  `monkeypatch.setattr('playlist_analyzer.get_*', ...)` и `tmp_path`.
- XSPF: не терять метаданные треков (`title`, `duration`, `extension`) при перезаписи;
  в `<location>` писать `file:///` + URL-encoding (`quote(..., safe='/:')`).
- Суффиксы выходных файлов `_siedited` (simple edition) и `_smedited` (smart edition) —
  намеренные, не переименовывать.
- Нумерацию пунктов меню (0–9) не менять.
- Формат отчёта сравнения: `xspf_diff.txt` для человека + `xspf_diff.json` (манифест)
  рядом для `create_new_file_with_diff`. Не возвращать парсинг txt регулярками.
- README: `README.md` — основной английский, `README.ru.md` — русский; вверху обоих
  ссылки-переключатели языка.
- Перед завершением задачи: `pytest -q` зелёный, чекбокс в `TASKS.md` отмечен.

## Текущее состояние
- Баги ядра исправлены (см. `TASKS.md`, эпик M1): порядок в merge, нормализация путей в diff,
  отказ от парсинга txt-отчёта, чистка конфига и импортов, JSON-манифест различий.
- M1 закрыт; M2 выполнен: ElementTree, CLI без конфига, относительные `<location>`,
  `examples/`, README EN/RU со скриншотом, release-workflow `.github/workflows/release.yml`.
- M3: T3.1 (репозиторий `awerty1/xspf-playlist-tool`, description, topics) и
  T3.2 (Release v1.0.0 с exe) выполнены. T3.3 (анонсы) решено не делать.
- M4 выполнен: `console.py` (единые цвета/ASCII, автоотключение в не-TTY и при `NO_COLOR`),
  `i18n.py` (язык по умолчанию `en`, `language = en|ru`), отображение путей вынесено в
  `get_display_path()`, добавлены CLI-подкоманды `argparse` (`--lang`, `--no-color`,
  `--version`), версия `1.1.0`; тесты: `tests/test_i18n_console.py`, `tests/test_cli.py`.
- Release-workflow собирает exe на Windows и zip `XSPF_Playlist_Tool-windows.zip`
  (exe + README/LICENSE/`config_example.ini`); `main.spec` не должен ссылаться на файлы,
  которых нет в чистом клоне (это проверяет `tests/test_main_spec.py`).
- Release v1.1.0 опубликован (тег `v1.1.0` на `main`); CI запускается по `push`
  и `workflow_dispatch` (без дублирующего `pull_request`), разделён на `test`
  (Ubuntu/Windows) и `test-macos` (`max-parallel: 1`, `macos-26-intel`), настроен
  `concurrency`; используются `actions/checkout@v5` и `actions/setup-python@v6`.

## Definition of Done
1. Поведение покрыто тестом (или изменён существующий).
2. `pytest -q` проходит.
3. README/TASKS обновлены, если изменилось поведение или интерфейс.
4. В диффе нет мусора и личных данных.
