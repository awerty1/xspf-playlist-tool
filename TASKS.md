# TASKS

Легенда: 🔴 — блокер публикации, 🟡 — важно, 🟢 — по возможности.
Статус: `[ ]` — не начато, `[~]` — в работе, `[x]` — готово.

## Решения
- Сначала чиним баги (M0–M1), затем сложные задачи вроде `ElementTree` (M2).
- Имена выходных файлов не меняем: `_siedited` = simple edition, `_smedited` = smart edition.
- README: два файла — `README.md` (английский, основной) и `README.ru.md` (русский),
  в начале каждого ссылки-переключатели языка.

## M0. Гигиена репозитория (🔴) — выполнено
- [x] **T0.1 .gitignore** — добавлены `FF.venv/`; исключения `!requirements.txt`,
  `!config_example.ini`, `!main.spec`.
- [x] **T0.2 requirements.txt** — `pytest>=8.0`; в README пометить, что runtime — stdlib (сделать в T2.5).
- [x] **T0.3 Конфиг и сборка в git** — `config_example.ini` создан вместо устаревшего
  `config_example.py.txt`; `main.spec` раскомментирован в `.gitignore`; `TODO.md` остаётся
  локальным (в `.gitignore`), его заменяет `TASKS.md`.
- [x] **T0.4 Личные данные** — в отслеживаемых файлах личных путей нет
  (локальный `config.ini` не в git). Историю git не переписывали.
- [x] **T0.5 CI** — `.github/workflows/ci.yml`: pytest на ubuntu + windows + macos, Python 3.11–3.13.
  Проверить зелёный прогон после первого push.

## M1. Корректность ядра (🔴) — выполнено
- [x] **T1.1 merge_playlists** — порядок через `dict.fromkeys`, нормализация до дедупликации,
  `stats.total_files` не перезаписывается, дубликаты попадают в статистику.
  Тест: `test_merge_playlists_preserves_order_and_deduplicates`.
- [x] **T1.2 diff** — сравнение по `clean_file_path` (URL-decoding, HTML-сущности, слэши),
  возвращает словарь с результатом. Тесты: `test_checkin_xspf_diff_normalizes_paths` и др.
- [x] **T1.3 create_from_diff** — читает JSON-манифест `xspf_diff.json` (пишется рядом с
  `xspf_diff.txt`), txt-отчёт регулярками больше не парсится. Пробелы в именах файлов
  кодируются. Тесты в `test_playlist_analyzer.py`.
- [x] **T1.4 Конфиг и импорты** — `normalize_path` возвращает прямые слэши для абсолютных путей,
  удалены мёртвые глобальные переменные и `get_goodbye_msg`, `goodbye_msg` вынесен
  в `styling_constants.GOODBYE_MESSAGE`, `import *` заменены явными импортами,
  `print` в `main.py` заменён на `ui.print_simple`. Тесты: `tests/test_config_manager.py`.
- [x] **T1.5 Simple replace: кодирование имён** — имена файлов декодируются и заново
  URL-кодируются (`%20`, `%27`), умная замена разбирает путь через `clean_file_path`.
- [x] **T1.6 Тесты** — 48 тестов: merge, diff, JSON-манифест, конфиг, кодирование путей,
  уникальные имена отчётов, пропуск создания плейлиста при пустой умной замене,
  XML/namespace/CDATA/сущности, CLI-аргументы (один и два плейлиста), относительные `<location>`,
  демо-примеры (`examples/`).
- [x] **T1.8 Кодировка консоли в exe** — `main.py` принудительно включает UTF-8 для
  stdout/stderr (`reconfigure`), чтобы символы `✓`/эмодзи не роняли программу при
  перенаправленном выводе в Windows. Проверено на собранном exe.
- [x] **T1.9 Умная замена без находок** — если не найден ни один файл, новый плейлист
  `_smedited.xspf` не создаётся (пути не изменились), отчёт `files_not_found.txt`
  по-прежнему пишется. Тест: `test_replace_path_smart_nothing_found_does_not_create_playlist`.
- [x] **T1.7 Уникальные имена отчётов** — существующие отчёты и плейлисты не перезаписываются:
  свободное имя получает суффикс `_1`, `_2` (`utils.get_unique_path`). Для diff пара
  `xspf_diff*.txt` + `.json` именуется согласованно, `create_new_file_with_diff` берёт
  самый свежий манифест. Тесты: `tests/test_utils.py`, `test_analyze_playlist_creates_unique_report_names`,
  `test_replace_path_simple_creates_unique_names`, `test_replace_path_smart_report_gets_unique_name`,
  `test_checkin_xspf_diff_creates_unique_reports_and_uses_latest_manifest`.

## M2. Надёжность и UX (🟡)
- [x] **T2.1 XSPF на ElementTree** — чтение (`read_playlist`) и правка `<location>`
  (`replace_path_simple`, `replace_path_smart`) идут через XML-дерево; остальные теги
  (`title`, `duration`, `extension`) и атрибуты сохраняются. Поддержаны namespace
  (префиксы XSPF/VLC не теряются), CDATA, сущности (`&amp;`, `&#39;`).
  Тесты: `test_read_playlist_supports_namespaces_cdata_entities_and_attributes`,
  `test_replace_path_simple_preserves_metadata_attributes_and_entities`,
  `test_replace_path_smart_preserves_metadata_and_handles_entities`.
- [x] **T2.2 Запуск без конфига** — до двух путей аргументами
  (`python main.py playlist1.xspf [playlist2.xspf]`, работает и для exe / drag-and-drop).
  Первый путь становится основным плейлистом, второй — вторым на сеанс; без `config.ini`
  программа использует значения по умолчанию в памяти без вопросов.
  `ConfigManager.init_default_config_in_memory()`. Тесты: `tests/test_main_cli.py`,
  `test_init_default_config_in_memory_does_not_create_file`.
- [x] **T2.3 Относительные `<location>`** — относительные пути разрешаются
  относительно папки плейлиста (`resolve_playlist_location`); абсолютные Windows/POSIX/UNC
  не меняются. Работает в анализе, diff, merge и т.д. Тесты:
  `test_read_playlist_resolves_relative_locations`,
  `test_analyze_playlist_handles_relative_locations`,
  `test_checkin_xspf_diff_resolves_relative_locations`,
  `test_is_absolute_file_path_cross_platform`.
- [x] **T2.4 examples/** — `examples/playlist_demo.xspf` (3 битые ссылки + рабочая
  относительная, пробелы/`&` в именах, `title`/`duration`/`extension`), папка-заглушка
  `examples/music/` с вложенной `album/`, пошаговый сценарий «до/после» в
  `examples/README.md` (анализ → `directory_path = examples/music` → умная замена →
  повторный анализ). Тест: `tests/test_examples.py`.
- [x] **T2.5 README** — `README.md` (EN, основной) + `README.ru.md` (RU) со ссылками-переключателями
  языка вверху; скриншот `docs/screenshot.svg`; бейджи CI, MIT и Python 3.11+; раздел
  «3 команды для запуска»; ссылка на Releases (exe); пометка про stdlib;
  описаны возможности, CLI, меню, результаты, XSPF/конфигурация и разработка.
- [x] **T2.6 Сборка exe** — `.github/workflows/release.yml`: по тегу `v*` на `windows-latest`
  собирается `XSPF_Playlist_Tool.exe` (PyInstaller 3.13), прогоняется smoke-тест запуска,
  exe загружается артефактом `XSPF_Playlist_Tool-windows` и прикрепляется к GitHub Release
  (`softprops/action-gh-release`).

## M3. Публикация (🟢)
- [x] **T3.1 Метаданные репозитория** — репозиторий переименован в `xspf-playlist-tool`,
  заданы description и topics (`xspf`, `vlc`, `playlist`, `repair`, `broken-links`, `music`,
  `cli`), ссылки в README обновлены.
- [x] **T3.2 Release v1.0.0** — тег `v1.0.0` на `main`; release-workflow собрал
  `XSPF_Playlist_Tool.exe`, прикрепил его к GitHub Release (авто-notes) и загрузил артефакт
  `XSPF_Playlist_Tool-windows`. По пути исправлен `main.spec`: убраны ссылки на
  неотслеживаемые `.gitkeep`, из-за которых CI-сборка падала; добавлен `tests/test_main_spec.py`.
- [ ] **T3.3 Анонсы (отложено)** — черновики постов для r/VLC, форума VideoLAN, Habr.
  Причина переноса: интерфейс пока полностью русский, проект сырой; вернуться после
  английской локализации UI и обкатки на первых пользователях.
