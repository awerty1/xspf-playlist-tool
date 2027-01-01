[English](README.md) | **Русский**

# XSPF Playlist Tool

[![CI](https://github.com/awerty1/xspf-playlist-tool/actions/workflows/ci.yml/badge.svg)](https://github.com/awerty1/xspf-playlist-tool/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/awerty1/xspf-playlist-tool)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

Консольная утилита для диагностики и ремонта XSPF-плейлистов (VLC): поиск битых ссылок,
простая и умная замена путей, сравнение двух плейлистов, создание плейлиста из различий
и объединение плейлистов.

- **Без runtime-зависимостей** — только стандартная библиотека Python.
- **Интерактивное меню и неинтерактивный CLI** (пункты `0`–`9` и подкоманды для скриптов).
- **Интерфейс на английском и русском** — по умолчанию английский; переключение через
  `--lang ru` или `language = ru` в `config.ini`.
- **Безопасно по умолчанию** — существующие отчёты и плейлисты не перезаписываются.

![Демо XSPF Playlist Tool](docs/screenshot.svg)

## Возможности

- **Анализ сломанных ссылок** — проверяет все `<location>` в XSPF-плейлисте и пишет отчёт
  с рабочими и битыми путями.
- **Простая замена путей** — заменяет базовую папку для всех треков, если файлы лежат
  в одной директории (без подпапок).
- **Умная замена путей** — рекурсивно ищет файлы по имени в выбранной папке, сохраняет
  исправленный плейлист в новый файл, сообщает об отсутствующих файлах и дубликатах.
- **Сравнение двух плейлистов** — находит общие и уникальные треки и создаёт читаемый
  отчёт `xspf_diff.txt` плюс JSON-манифест (`xspf_diff.json`) для следующей операции.
- **Создание плейлиста из различий** — собирает новый XSPF-файл из треков, уникальных для
  одного плейлиста, используя JSON-манифест.
- **Объединение плейлистов** — объединяет два плейлиста в новый без дубликатов
  с сохранением порядка.

## Быстрый старт (3 команды)

Нужен **Python 3.11+**. Устанавливать ничего не нужно — runtime использует только стандартную
библиотеку.

```bash
git clone https://github.com/awerty1/xspf-playlist-tool.git
cd xspf-playlist-tool
python main.py examples/playlist_demo.xspf
```

Откроется интерактивное меню. Чтобы пройти полный сценарий ремонта, смотрите
[`examples/README.md`](examples/README.md).

### Готовый exe для Windows

Скачайте `XSPF_Playlist_Tool-windows.zip` (или отдельный `XSPF_Playlist_Tool.exe`) из
[GitHub Releases](https://github.com/awerty1/xspf-playlist-tool/releases) и запустите с путём
к плейлисту (или перетащите `.xspf`-файл на exe):

```powershell
.\XSPF_Playlist_Tool.exe path\to\playlist.xspf
```

В zip-архив входят exe, `README.md`, `README.ru.md`, `LICENSE` и `config_example.ini`.

## Запуск из консоли

### Интерактивное меню

```bash
python main.py
python main.py path/to/playlist.xspf
python main.py path/to/playlist1.xspf path/to/playlist2.xspf
```

- Принимается до двух позиционных путей: первый становится основным плейлистом, второй —
  вторым плейлистом на время сеанса.
- Пути к плейлистам работают даже без `config.ini` — значения по умолчанию используются
  в памяти на этот запуск.
- В Windows перетаскивание `.xspf` на `XSPF_Playlist_Tool.exe` передаёт путь аргументом.

### Неинтерактивные команды

```bash
python main.py analyze playlist.xspf [--report report.txt]
python main.py replace-simple playlist.xspf new/base/folder [--output-dir DIR]
python main.py replace-smart playlist.xspf music/folder [--not-found report.txt] [--output-dir DIR]
python main.py diff playlist1.xspf playlist2.xspf [--report xspf_diff.txt]
python main.py from-diff [--diff-file xspf_diff.txt] [--output diff_playlist.xspf]
python main.py merge playlist1.xspf playlist2.xspf [--output merged.xspf]
```

Глобальные опции: `--lang {en,ru}` (язык интерфейса на запуск), `--no-color`, `--version`,
`-h/--help`. В CLI-режиме нет вопросов, очистки экрана и задержки при выходе. Цвета
отключаются автоматически, если вывод не TTY или задан `NO_COLOR`. Ошибки идут в `stderr`.
Коды возврата: `0` успех, `1` ошибка операции, `2` неверные аргументы или нет входного файла.

## Меню

| # | Действие |
|---|---|
| `0` | Редактирование `config.ini` |
| `1` | Анализ сломанных путей |
| `2` | Простая замена путей |
| `3` | Умная замена путей |
| `4` | Сравнение двух плейлистов |
| `5` | Создание плейлиста из различий |
| `6` | Объединение двух плейлистов |
| `7` | Обновить настройки из конфига |
| `8` | Показать текущие настройки |
| `9` | Выход |

## Результаты и безопасность

| Операция | Результат |
|---|---|
| Анализ | `broken_links/broken_links.txt` |
| Простая замена | `playlists_edited/<имя>_siedited.xspf` |
| Умная замена | `playlists_edited/<имя>_smedited.xspf` и `broken_links/files_not_found.txt` |
| Сравнение | `broken_links/xspf_diff.txt` + `xspf_diff.json` |
| Плейлист из различий | `playlists/diff_playlist.xspf` |
| Объединение | `playlists_edited/merged_playlist.xspf` |

Существующие отчёты и плейлисты не перезаписываются: если файл с таким именем уже есть,
к имени добавляется суффикс `_1`, `_2`, ... (например, `xspf_diff.txt` → `xspf_diff_1.txt`).
Суффиксы `_siedited` и `_smedited` — намеренные имена файлов. Если умная замена не нашла
ни одного файла, новый плейлист не создаётся (пишется только отчёт).

## Работа с XSPF

- Плейлисты читаются и правятся через `xml.etree.ElementTree`.
- Namespace и префиксы (`xspf`, `vlc`) сохраняются; метаданные треков (`title`, `duration`,
  `extension`, `vlc:id`), атрибуты, XML-сущности (`&amp;`, `&#39;`) и CDATA не теряются.
- Значения `<location>` пишутся как `file:///` + URL-кодированный путь.
- Относительные `<location>` разрешаются относительно папки плейлиста; абсолютные
  Windows/POSIX/UNC-пути остаются как есть.

## Конфигурация

`config.ini` ищется рядом со скриптом (или рядом с exe). При первом обычном запуске он
создаётся со значениями по умолчанию; `config_example.ini` — шаблон для справки. Пути могут
быть абсолютными, относительными от папки программы или содержать переменные окружения
Windows. Основные параметры:

- `[PATHS]` — `first_playlist`, `second_playlist`, `diff_playlist`, `new_path`,
  `directory_path`.
- `[DIRECTORIES]` и `[FILES]` — куда сохранять отредактированные плейлисты и отчёты.
- `[SETTINGS]` — `language` (`en` или `ru`, по умолчанию `en`), `auto_create_dirs`,
  `use_relative_paths`, `show_debug_info`.

Пути к плейлистам, переданные аргументами командной строки, действуют только на текущий
сеанс и не сохраняются в `config.ini`. `use_relative_paths` меняет только *отображение*
путей: операции всегда работают с нормализованными абсолютными путями, а пути вне папки
программы остаются абсолютными даже в относительном режиме. Язык переключается в редакторе
конфигурации (пункт `8`) или на запуск флагом `--lang ru`.

## Разработка

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

В `requirements.txt` только зависимости для тестов (`pytest`). CI гоняет тесты на Ubuntu,
Windows и macOS с Python 3.11, 3.12 и 3.13.

Сборка Windows exe через PyInstaller:

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm main.spec
```

Пуш тега вида `v1.1.0` запускает workflow `Release`: он собирает exe на Windows, прогоняет
smoke-тест, пакует exe вместе с документацией и `config_example.ini` в zip-архив, загружает
артефакты и прикрепляет их к GitHub Release.

## Структура проекта

```text
main.py                # Точка входа, CLI-подкоманды и цикл интерактивного меню
ui.py                  # Вывод в консоль: меню, таблицы, ввод
console.py             # Общие цвета, ASCII-маркеры, отключение цветов вне TTY/при NO_COLOR
i18n.py                # Локализация English/Russian и функция t()
playlist_analyzer.py   # Основные операции: анализ, замена, diff, merge
utils.py               # XSPF-хелперы, работа с путями, поиск файлов, статистика
config_manager.py      # Работа с config.ini и нормализация путей
config.py              # Геттеры путей из конфига
styling_constants.py   # Константы интерфейса и версия приложения
tests/                 # pytest-тесты (tmp_path, реальные файлы не трогают)
examples/              # Демо-плейлист, заглушки музыки и сценарий
docs/                  # Изображения для README
config_example.ini     # Шаблон конфигурации для документации
main.spec              # Спецификация сборки PyInstaller
TASKS.md               # Бэклог и план
```

## Лицензия

[MIT](LICENSE)
