"""
Простой механизм локализации интерфейса (English / Russian) без внешних зависимостей.
Язык по умолчанию — английский.
"""

from typing import Any

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "ru")

_MESSAGES: dict[str, dict[str, str]] = {
    # --- Общие ---
    "common.program_directory": {
        "en": "Program directory: {path}",
        "ru": "Директория программы: {path}",
    },
    "common.press_enter": {
        "en": "Press Enter to continue... ",
        "ru": "Нажмите Enter для продолжения... ",
    },
    "common.press_enter_return": {
        "en": "Press Enter to return to menu... ",
        "ru": "Нажмите Enter для возврата в меню... ",
    },
    "common.file_not_found": {
        "en": "File not found: {path}",
        "ru": "Файл не найден: {path}",
    },
    "common.access_error": {
        "en": "Access error: {error}",
        "ru": "Ошибка доступа: {error}",
    },
    "common.make_sure_write": {
        "en": "Make sure you have write permissions.",
        "ru": "Убедитесь, что у вас есть права на запись.",
    },
    "common.make_sure_write_dir": {
        "en": "Make sure you have write permissions for the directory.",
        "ru": "Убедитесь, что у вас есть права на запись в директорию.",
    },
    "common.make_sure_read_write": {
        "en": "Make sure you have read/write permissions.",
        "ru": "Убедитесь, что у вас есть права на чтение/запись.",
    },
    "common.using_absolute_paths_tip": {
        "en": "Use absolute paths for reliability!",
        "ru": "Совет: Используйте абсолютные пути для надежности!",
    },
    "common.edit_config_tip": {
        "en": "Open config.ini in a text editor and edit the paths.",
        "ru": "Откройте config.ini в блокноте и отредактируйте пути.",
    },
    "common.yes_examples": {
        "en": "y, yes",
        "ru": "д, да",
    },
    "goodbye.message": {
        "en": "You have successfully exited the program. Have a nice day!",
        "ru": "Вы успешно вышли из программы. Хорошего вам дня!",
    },
    "goodbye.date_time": {
        "en": "Date and time: {time}",
        "ru": "Дата и время: {time}",
    },
    "xspf.default_title": {
        "en": "Playlist",
        "ru": "Плейлист",
    },

    # --- Ошибки/префиксы консоли ---
    "ui.error_prefix": {
        "en": "[X] ERROR: ",
        "ru": "[X] ОШИБКА: ",
    },
    "ui.success_prefix": {
        "en": "[OK] SUCCESS: ",
        "ru": "[OK] УСПЕХ: ",
    },
    "ui.warning_prefix": {
        "en": "[!] WARNING: ",
        "ru": "[!] ВНИМАНИЕ: ",
    },
    "ui.info_prefix": {
        "en": "[i] INFO: ",
        "ru": "[i] ИНФО: ",
    },
    "ui.directory_line": {
        "en": "Directory: {path}",
        "ru": "Директория: {path}",
    },

    # --- ui.py ---
    "ui.header.version": {
        "en": "Version: {version} | Time: {time}",
        "ru": "Версия: {version} | Время: {time}",
    },
    "ui.operation_prefix": {
        "en": "OPERATION: {name}",
        "ru": "ОПЕРАЦИЯ: {name}",
    },
    "ui.results_prefix": {
        "en": "RESULTS: {name}",
        "ru": "РЕЗУЛЬТАТЫ: {name}",
    },
    "ui.statistics": {
        "en": "STATISTICS:",
        "ru": "СТАТИСТИКА:",
    },
    "ui.total_files": {
        "en": "  Total files: {total}",
        "ru": "  Всего файлов: {total}",
    },
    "ui.success_count": {
        "en": "  Successful: {success}",
        "ru": "  Успешно: {success}",
    },
    "ui.failed_count": {
        "en": "  Errors: {failed}",
        "ru": "  Ошибок: {failed}",
    },
    "ui.success_rate": {
        "en": "  Success rate: {percentage:.1f}%",
        "ru": "  Успешность: {percentage:.1f}%",
    },
    "ui.execution_time": {
        "en": "EXECUTION TIME:",
        "ru": "ВРЕМЯ ВЫПОЛНЕНИЯ:",
    },
    "ui.seconds": {
        "en": "  {seconds:.2f} seconds",
        "ru": "  {seconds:.2f} секунд",
    },
    "ui.result_saved": {
        "en": "RESULT SAVED:",
        "ru": "РЕЗУЛЬТАТ СОХРАНЕН:",
    },
    "ui.report_created": {
        "en": "REPORT CREATED:",
        "ru": "ОТЧЕТ СОЗДАН:",
    },
    "ui.more_items": {
        "en": "  ... and {count} more items",
        "ru": "  ... и еще {count} элементов",
    },
    "ui.current_paths": {
        "en": "CURRENT PATHS",
        "ru": "ТЕКУЩИЕ ПУТИ",
    },
    "ui.main_playlist": {
        "en": "Main playlist",
        "ru": "Основной плейлист",
    },
    "ui.second_playlist": {
        "en": "Second playlist",
        "ru": "Второй плейлист",
    },
    "ui.main_playlist_not_found": {
        "en": "Main playlist not found",
        "ru": "Основной плейлист не найден",
    },
    "ui.second_playlist_not_found": {
        "en": "Second playlist not found",
        "ru": "Второй плейлист не найден",
    },
    "ui.use_item_zero": {
        "en": "Use menu item 0 to set the correct path",
        "ru": "Используйте пункт 0 для настройки правильного пути",
    },
    "ui.menu": {
        "en": "MENU",
        "ru": "МЕНЮ",
    },
    "ui.menu.0.title": {
        "en": "Edit configuration file",
        "ru": "Редактировать конфигурационный файл",
    },
    "ui.menu.0.desc": {
        "en": "Change all program paths and settings",
        "ru": "Изменение всех путей и настроек программы",
    },
    "ui.menu.1.title": {
        "en": "Analyze broken paths",
        "ru": "Анализ сломанных путей",
    },
    "ui.menu.1.desc": {
        "en": "Analyzes all broken links in the playlist\nand creates a detailed report of non-working paths",
        "ru": "Анализирует все сломанные ссылки в плейлисте\nи составляет подробный отчет о неработающих путях",
    },
    "ui.menu.2.title": {
        "en": "Simple path replacement",
        "ru": "Простая замена путей",
    },
    "ui.menu.2.desc": {
        "en": "Replaces the base folder for all files\nsuitable when all files are in one directory",
        "ru": "Заменяет базовый путь до папки для всех файлов\nподходит, когда все файлы находятся в одной директории",
    },
    "ui.menu.3.title": {
        "en": "Smart path replacement",
        "ru": "Умная замена путей",
    },
    "ui.menu.3.desc": {
        "en": "Searches files by name in the specified folder\nand all subfolders, then updates paths",
        "ru": "Ищет файлы по названию в указанной директории\nи всех её подпапках, затем обновляет пути",
    },
    "ui.menu.4.title": {
        "en": "Compare two playlists",
        "ru": "Сравнение двух плейлистов",
    },
    "ui.menu.4.desc": {
        "en": "Finds differences between two XSPF files\nidentifies unique tracks in each playlist",
        "ru": "Находит различия между двумя XSPF файлами\nопределяет уникальные треки в каждом плейлисте",
    },
    "ui.menu.5.title": {
        "en": "Create playlist from differences",
        "ru": "Создание плейлиста из различий",
    },
    "ui.menu.5.desc": {
        "en": "Creates a new XSPF file from the found differences\nincludes only tracks unique in the comparison",
        "ru": "Создает новый XSPF файл на основе найденных различий\nвключает только уникальные треки из сравнения",
    },
    "ui.menu.6.title": {
        "en": "Merge two playlists",
        "ru": "Объединение двух плейлистов",
    },
    "ui.menu.6.desc": {
        "en": "Creates a new XSPF file merging tracks from two files\nwithout duplicates",
        "ru": "Создает новый XSPF файл, объединяя треки из двух файлов\nбез дубликатов",
    },
    "ui.menu.7.title": {
        "en": "Reload settings from config",
        "ru": "Обновить настройки из конфига",
    },
    "ui.menu.7.desc": {
        "en": "Reloads settings from config.ini\nwithout restarting the program",
        "ru": "Перезагружает настройки из config.ini\nбез перезапуска программы",
    },
    "ui.menu.8.title": {
        "en": "Show current settings",
        "ru": "Показать текущие настройки",
    },
    "ui.menu.8.desc": {
        "en": "Displays all current paths, directories and files\nand checks whether they exist",
        "ru": "Отображает все текущие пути, директории и файлы\nс проверкой их существования",
    },
    "ui.menu.9.title": {
        "en": "Exit",
        "ru": "Выход из программы",
    },
    "ui.menu.9.desc": {
        "en": "Finish work",
        "ru": "Завершение работы с сохранением всех изменений",
    },
    "ui.choose_option": {
        "en": "Choose an option (0-9): ",
        "ru": "Выберите вариант (0-9): ",
    },
    "ui.enter_number": {
        "en": "Please enter a number.",
        "ru": "Пожалуйста, введите число.",
    },
    "ui.enter_number_0_9": {
        "en": "Please enter a number from 0 to 9.",
        "ru": "Пожалуйста, введите число от 0 до 9.",
    },
    "ui.enter_valid_number": {
        "en": "Please enter a valid number.",
        "ru": "Пожалуйста, введите корректное число.",
    },
    "ui.current_settings": {
        "en": "CURRENT SETTINGS",
        "ru": "ТЕКУЩИЕ НАСТРОЙКИ ПРОГРАММЫ",
    },
    "ui.config_file": {
        "en": "Configuration file:",
        "ru": "Конфигурационный файл:",
    },
    "ui.program_directory": {
        "en": "Program directory",
        "ru": "Директория программы",
    },
    "ui.paths_table": {
        "en": "PATHS",
        "ru": "ПУТИ",
    },
    "ui.reports_table": {
        "en": "REPORT FILES",
        "ru": "ФАЙЛЫ ОТЧЕТОВ",
    },
    "ui.directories_table": {
        "en": "DIRECTORIES",
        "ru": "ДИРЕКТОРИИ",
    },
    "ui.parameter": {
        "en": "Parameter",
        "ru": "Параметр",
    },
    "ui.path": {
        "en": "Path",
        "ru": "Путь",
    },
    "ui.status": {
        "en": "Status",
        "ru": "Статус",
    },
    "ui.report_type": {
        "en": "Report type",
        "ru": "Тип отчета",
    },
    "ui.directory": {
        "en": "Directory",
        "ru": "Директория",
    },
    "ui.diff_playlist": {
        "en": "Diff playlist",
        "ru": "Плейлист разницы",
    },
    "ui.replacement_path": {
        "en": "Replacement path",
        "ru": "Путь для замены",
    },
    "ui.search_directory": {
        "en": "Search directory",
        "ru": "Директория поиска",
    },
    "ui.broken_links_report": {
        "en": "Broken links report",
        "ru": "Отчет о сломанных ссылках",
    },
    "ui.diff_file": {
        "en": "Diff file",
        "ru": "Файл различий",
    },
    "ui.not_found_report": {
        "en": "Not found files report",
        "ru": "Файл ненайденных файлов",
    },
    "ui.playlists_dir": {
        "en": "Playlists",
        "ru": "Плейлисты",
    },
    "ui.playlists_edited_dir": {
        "en": "Edited playlists",
        "ru": "Отред. плейлисты",
    },
    "ui.broken_links_dir": {
        "en": "Broken links",
        "ru": "Сломанные ссылки",
    },
    "ui.status_exists": {
        "en": "[OK] Exists",
        "ru": "[OK] Существует",
    },
    "ui.status_not_found": {
        "en": "[X] Not found",
        "ru": "[X] Не найден",
    },
    "ui.status_not_found_f": {
        "en": "[X] Not found",
        "ru": "[X] Не найдена",
    },
    "ui.status_not_checked": {
        "en": "[?] Not checked",
        "ru": "[?] Не проверяется",
    },
    "ui.status_not_set": {
        "en": "[-] Not set",
        "ru": "[-] Не задан",
    },
    "ui.status_not_set_f": {
        "en": "[-] Not set",
        "ru": "[-] Не задана",
    },
    "ui.not_set": {
        "en": "(not set)",
        "ru": "(не задан)",
    },
    "ui.not_set_f": {
        "en": "(not set)",
        "ru": "(не задана)",
    },
    "ui.statistics_title": {
        "en": "STATISTICS",
        "ru": "СТАТИСТИКА",
    },
    "ui.directories_stat": {
        "en": "Directories:",
        "ru": "Директории:",
    },
    "ui.playlists_stat": {
        "en": "Playlists:",
        "ru": "Плейлисты:",
    },
    "ui.some_dirs_missing": {
        "en": "Some directories do not exist",
        "ru": "Некоторые директории не существуют",
    },
    "ui.dirs_created_when_needed": {
        "en": "They will be created when needed",
        "ru": "Они будут созданы при необходимости",
    },

    # --- main.py ---
    "main.config_not_found": {
        "en": "Configuration file not found!",
        "ru": "Конфигурационный файл не найден!",
    },
    "main.creating_config": {
        "en": "Creating default configuration file...",
        "ru": "Создаю файл с настройками по умолчанию...",
    },
    "main.config_created": {
        "en": "Configuration file created successfully!",
        "ru": "Конфигурационный файл создан успешно!",
    },
    "main.use_item_zero_settings": {
        "en": "Use menu item 0 to edit settings",
        "ru": "Используйте пункт 0 в меню для редактирования настроек",
    },
    "main.paths_converted_absolute": {
        "en": "All paths are automatically converted to absolute relative to the program",
        "ru": "Все пути автоматически преобразуются в абсолютные относительно программы",
    },
    "main.config_create_error": {
        "en": "Error creating configuration: {error}",
        "ru": "Ошибка при создании конфигурации: {error}",
    },
    "main.settings_updated": {
        "en": "Settings updated successfully!",
        "ru": "Настройки успешно обновлены!",
    },
    "main.settings_update_failed": {
        "en": "Failed to update settings!",
        "ru": "Не удалось обновить настройки!",
    },
    "main.playlist_file_not_found": {
        "en": "Playlist file not found: {path}",
        "ru": "Файл плейлиста не найден: {path}",
    },
    "main.file_not_found": {
        "en": "File not found: {path}",
        "ru": "Файл не найден: {path}",
    },
    "main.search_dir_not_found": {
        "en": "Search directory not found: {path}",
        "ru": "Директория для поиска не найдена: {path}",
    },
    "main.using_replacement_path": {
        "en": "Using replacement path: {path}",
        "ru": "Используется путь для замены: {path}",
    },
    "main.one_or_both_not_found_colon": {
        "en": "One or both playlist files not found:",
        "ru": "Один или оба файла плейлистов не найдены:",
    },
    "main.one_or_both_not_found": {
        "en": "One or both playlist files not found.",
        "ru": "Один или оба файла плейлистов не найдены.",
    },
    "main.or_check_config": {
        "en": "Or check that config.ini exists in the program directory.",
        "ru": "Или проверьте наличие файла config.ini в директории программы.",
    },
    "main.exit_countdown": {
        "en": "Program will exit in {seconds} seconds...",
        "ru": "Программа завершится через {seconds} секунды...",
    },
    "main.interrupted": {
        "en": "Program interrupted by user.",
        "ru": "Программа прервана пользователем.",
    },
    "main.error_occurred": {
        "en": "An error occurred: {error}",
        "ru": "Произошла ошибка: {error}",
    },
    "main.critical_error": {
        "en": "Critical error: {error}",
        "ru": "Критическая ошибка: {error}",
    },
    "main.op.edit_config.name": {
        "en": "Edit configuration",
        "ru": "Редактирование конфигурации",
    },
    "main.op.edit_config.desc": {
        "en": "Change program settings",
        "ru": "Изменение настроек программы",
    },
    "main.op.analyze.name": {
        "en": "Analyze broken links",
        "ru": "Анализ сломанных ссылок",
    },
    "main.op.analyze.desc": {
        "en": "Check path validity in the playlist",
        "ru": "Проверка работоспособности путей в плейлисте",
    },
    "main.op.simple.name": {
        "en": "Simple path replacement",
        "ru": "Простая замена путей",
    },
    "main.op.simple.desc": {
        "en": "Replace base path for all files",
        "ru": "Замена базового пути для всех файлов",
    },
    "main.op.smart.name": {
        "en": "Smart path replacement",
        "ru": "Умная замена путей",
    },
    "main.op.smart.desc": {
        "en": "Search files by name in directories",
        "ru": "Поиск файлов по имени в директориях",
    },
    "main.op.diff.name": {
        "en": "Compare playlists",
        "ru": "Сравнение плейлистов",
    },
    "main.op.diff.desc": {
        "en": "Find differences between two XSPF files",
        "ru": "Поиск различий между двумя XSPF файлами",
    },
    "main.op.from_diff.name": {
        "en": "Create playlist from differences",
        "ru": "Создание плейлиста из различий",
    },
    "main.op.from_diff.desc": {
        "en": "Create new XSPF file from differences",
        "ru": "Создание нового XSPF файла на основе различий",
    },
    "main.op.merge.name": {
        "en": "Merge playlists",
        "ru": "Объединение плейлистов",
    },
    "main.op.merge.desc": {
        "en": "Create new XSPF file with unique tracks",
        "ru": "Создание нового XSPF файла с уникальными треками",
    },
    "main.op.reload.name": {
        "en": "Reload settings",
        "ru": "Обновление настроек",
    },
    "main.op.reload.desc": {
        "en": "Reload configuration from file",
        "ru": "Перезагрузка конфигурации из файла",
    },
    "main.op.view.name": {
        "en": "View settings",
        "ru": "Просмотр настроек",
    },
    "main.op.view.desc": {
        "en": "Show all current program parameters",
        "ru": "Отображение всех текущих параметров программы",
    },
    "main.op.exit.name": {
        "en": "Exit",
        "ru": "Завершение работы",
    },
    "main.op.exit.desc": {
        "en": "Exit the program",
        "ru": "Выход из программы",
    },

    # --- playlist_analyzer.py ---
    "analyzer.op.analyze": {
        "en": "Analyze broken links",
        "ru": "Анализ сломанных ссылок",
    },
    "analyzer.op.simple": {
        "en": "Simple path replacement",
        "ru": "Простая замена путей",
    },
    "analyzer.op.smart": {
        "en": "Smart path replacement",
        "ru": "Умная замена путей",
    },
    "analyzer.op.diff": {
        "en": "Compare playlists",
        "ru": "Сравнение плейлистов",
    },
    "analyzer.op.from_diff": {
        "en": "Create playlist from differences",
        "ru": "Создание плейлиста из различий",
    },
    "analyzer.op.merge": {
        "en": "Merge playlists",
        "ru": "Объединение плейлистов",
    },
    "analyzer.analyze.read_failed": {
        "en": "Failed to read paths from playlist: {path}",
        "ru": "Не удалось прочитать пути из плейлиста: {path}",
    },
    "analyzer.analyze.playlist": {
        "en": "Analyzed playlist: {name}",
        "ru": "Анализируемый плейлист: {name}",
    },
    "analyzer.analyze.total_to_check": {
        "en": "Total files to check: {count}",
        "ru": "Всего файлов для проверки: {count}",
    },
    "analyzer.analyze.checking_files": {
        "en": "Checking files...",
        "ru": "Проверка файлов...",
    },
    "analyzer.analyze.progress_prefix": {
        "en": "Checking links:",
        "ru": "Проверка ссылок:",
    },
    "analyzer.analyze.report_title": {
        "en": "Playlist analysis report: {name}\n",
        "ru": "Отчет анализа плейлиста: {name}\n",
    },
    "analyzer.analyze.report_created_at": {
        "en": "Created at: {date}\n",
        "ru": "Дата создания: {date}\n",
    },
    "analyzer.analyze.report_total": {
        "en": "Total files: {count}\n",
        "ru": "Всего файлов: {count}\n",
    },
    "analyzer.analyze.report_working": {
        "en": "Working links: {count}\n",
        "ru": "Рабочих ссылок: {count}\n",
    },
    "analyzer.analyze.report_broken": {
        "en": "Broken links: {count}\n",
        "ru": "Сломанных ссылок: {count}\n",
    },
    "analyzer.analyze.report_broken_section": {
        "en": "BROKEN LINKS ({count}):",
        "ru": "СЛОМАННЫЕ ССЫЛКИ ({count}):",
    },
    "analyzer.analyze.report_working_section": {
        "en": "WORKING LINKS ({count}):",
        "ru": "РАБОЧИЕ ССЫЛКИ ({count}):",
    },
    "analyzer.analyze.results": {
        "en": "ANALYSIS RESULTS: {name}",
        "ru": "РЕЗУЛЬТАТЫ АНАЛИЗА: {name}",
    },
    "analyzer.analyze.broken_section": {
        "en": "BROKEN LINKS ({count}):",
        "ru": "СЛОМАННЫЕ ССЫЛКИ ({count}):",
    },
    "analyzer.analyze.more_links": {
        "en": "... and {count} more links",
        "ru": "... и еще {count} ссылок",
    },
    "analyzer.analyze.no_broken": {
        "en": "NO BROKEN LINKS FOUND",
        "ru": "СЛОМАННЫХ ССЫЛОК НЕ НАЙДЕНО",
    },
    "analyzer.analyze.report_saved": {
        "en": "Report saved:",
        "ru": "Отчет сохранен:",
    },
    "analyzer.analyze.report_file": {
        "en": "   File: {path}",
        "ru": "   Файл: {path}",
    },
    "analyzer.analyze.report_size": {
        "en": "   Size: {size:,} bytes",
        "ru": "   Размер: {size:,} байт",
    },
    "analyzer.analyze.recommendations": {
        "en": "RECOMMENDATIONS:",
        "ru": "РЕКОМЕНДАЦИИ:",
    },
    "analyzer.analyze.rec1": {
        "en": "   1. Check that the listed files exist",
        "ru": "   1. Проверьте существование указанных файлов",
    },
    "analyzer.analyze.rec2": {
        "en": "   2. Use 'Smart path replacement' (menu item 3)",
        "ru": "   2. Используйте 'Умную замену путей' (пункт 3 в меню)",
    },
    "analyzer.analyze.rec3": {
        "en": "   3. Check file access permissions",
        "ru": "   3. Проверьте права доступа к файлам",
    },
    "analyzer.analyze.error": {
        "en": "Error analyzing playlist: {error}",
        "ru": "Ошибка при анализе плейлиста: {error}",
    },

    "analyzer.simple.source_playlist": {
        "en": "Source playlist: {path}",
        "ru": "Исходный плейлист: {path}",
    },
    "analyzer.simple.new_path": {
        "en": "New path: {path}",
        "ru": "Новый путь: {path}",
    },
    "analyzer.simple.output_file": {
        "en": "Output file: {path}",
        "ru": "Выходной файл: {path}",
    },
    "analyzer.no_tracks": {
        "en": "No tracks found in the playlist",
        "ru": "В плейлисте не найдено треков",
    },
    "analyzer.total_tracks": {
        "en": "Total tracks to process: {count}",
        "ru": "Всего треков для обработки: {count}",
    },
    "analyzer.simple.replacing": {
        "en": "Replacing paths...",
        "ru": "Замена путей...",
    },
    "analyzer.simple.progress_prefix": {
        "en": "Processing:",
        "ru": "Обработка:",
    },
    "analyzer.simple.no_examples": {
        "en": "No tracks to show replacement examples.",
        "ru": "Нет треков для отображения примеров.",
    },
    "analyzer.simple.replaced_paths": {
        "en": "REPLACED PATHS:",
        "ru": "ЗАМЕНЕННЫЕ ПУТИ:",
    },
    "analyzer.simple.old_path": {
        "en": "     Old path: {path}",
        "ru": "     Старый путь: {path}",
    },
    "analyzer.simple.new_path_in_playlist": {
        "en": "     New path (in playlist): {path}",
        "ru": "     Новый путь (в плейлисте): {path}",
    },
    "analyzer.simple.new_path_decoded": {
        "en": "     New path (decoded): {path}",
        "ru": "     Новый путь (декодированный): {path}",
    },
    "analyzer.results": {
        "en": "RESULTS:",
        "ru": "РЕЗУЛЬТАТЫ:",
    },
    "analyzer.simple.success": {
        "en": "REPLACEMENT COMPLETED SUCCESSFULLY",
        "ru": "ЗАМЕНА ВЫПОЛНЕНА УСПЕШНО",
    },
    "analyzer.simple.processed": {
        "en": "Tracks processed: {count}",
        "ru": "Обработано треков: {count}",
    },
    "analyzer.simple.new_playlist": {
        "en": "New playlist: {path}",
        "ru": "Новый плейлист: {path}",
    },
    "analyzer.file_size": {
        "en": "File size: {size:,} bytes",
        "ru": "Размер файла: {size:,} байт",
    },
    "analyzer.simple.info": {
        "en": "INFORMATION:",
        "ru": "ИНФОРМАЦИЯ:",
    },
    "analyzer.simple.info_old": {
        "en": "  - Old paths: shown without file:///",
        "ru": "  - Старые пути: отображаются без file:///",
    },
    "analyzer.simple.info_new_saved": {
        "en": "  - New paths in playlist: saved with file:/// and URL-encoding",
        "ru": "  - Новые пути в плейлисте: сохраняются с file:/// и URL-encoding",
    },
    "analyzer.simple.info_new_view": {
        "en": "  - New paths for viewing: shown decoded",
        "ru": "  - Новые пути для просмотра: показываются декодированными",
    },
    "analyzer.simple.file_not_created": {
        "en": "File was not created: {path}",
        "ru": "Файл не был создан: {path}",
    },
    "analyzer.simple.error": {
        "en": "Error replacing paths: {error}",
        "ru": "Ошибка при замене путей: {error}",
    },

    "analyzer.smart.search_dir": {
        "en": "Search directory: {path}",
        "ru": "Используется папка для поиска: {path}",
    },
    "analyzer.smart.progress_prefix": {
        "en": "Searching files:",
        "ru": "Поиск файлов:",
    },
    "analyzer.smart.report_missing": {
        "en": "Missing files: {count}\n\n",
        "ru": "Отсутствующие файлы: {count}\n\n",
    },
    "analyzer.smart.report_none_missing": {
        "en": "No missing files found!\n",
        "ru": "Отсутствующих файлов не найдено!\n",
    },
    "analyzer.smart.report_duplicates": {
        "en": "\nDuplicates found: {count}\n",
        "ru": "\nНайдено дубликатов: {count}\n",
    },
    "analyzer.smart.report_file_found": {
        "en": "\nFile \"{name}\" found in:\n",
        "ru": "\nФайл \"{name}\" найден в:\n",
    },
    "analyzer.smart.results": {
        "en": "SMART REPLACEMENT RESULTS",
        "ru": "РЕЗУЛЬТАТЫ УМНОЙ ЗАМЕНЫ",
    },
    "analyzer.smart.not_found_section": {
        "en": "NOT FOUND FILES ({count}):",
        "ru": "НЕНАЙДЕННЫЕ ФАЙЛЫ ({count}):",
    },
    "analyzer.smart.more_files": {
        "en": "... and {count} more files",
        "ru": "... и еще {count} файлов",
    },
    "analyzer.smart.nothing_found": {
        "en": "No files found: paths were not changed, new playlist was not created.",
        "ru": "Ни один файл не найден: пути не изменились, новый плейлист не создан.",
    },
    "analyzer.smart.results_saved": {
        "en": "Results saved:",
        "ru": "Результаты сохранены:",
    },
    "analyzer.smart.new_playlist": {
        "en": "   - New playlist: {path}",
        "ru": "   - Новый плейлист: {path}",
    },
    "analyzer.smart.replaced_count": {
        "en": "   - Tracks replaced: {count} of {total}",
        "ru": "   - Заменено треков: {count} из {total}",
    },
    "analyzer.smart.no_new_playlist": {
        "en": "   - New playlist not created (tracks replaced: 0)",
        "ru": "   - Новый плейлист не создан (заменено треков: 0)",
    },
    "analyzer.smart.report_path": {
        "en": "   - Report: {path}",
        "ru": "   - Отчет: {path}",
    },
    "analyzer.smart.error": {
        "en": "Error in smart path replacement: {error}",
        "ru": "Ошибка при умной замене путей: {error}",
    },

    "analyzer.diff.read_error": {
        "en": "Error reading playlists.",
        "ru": "Ошибка при чтении плейлистов.",
    },
    "analyzer.diff.report_title": {
        "en": "Differences between {p1} and {p2}:\n\n",
        "ru": "Разница между {p1} и {p2}:\n\n",
    },
    "analyzer.diff.identical": {
        "en": "Playlists are identical.\n",
        "ru": "Плейлисты идентичны.\n",
    },
    "analyzer.diff.unique_in": {
        "en": "Unique in {name} ({count}):\n",
        "ru": "Уникальные в {name} ({count}):\n",
    },
    "analyzer.diff.report_stats_title": {
        "en": "\n--- Statistics ---\n",
        "ru": "\n--- Статистика ---\n",
    },
    "analyzer.diff.report_total_diffs": {
        "en": "Total differences: {count}\n",
        "ru": "Всего различий: {count}\n",
    },
    "analyzer.diff.report_unique_count": {
        "en": "Unique in {name}: {count}\n",
        "ru": "Уникальных в {name}: {count}\n",
    },
    "analyzer.diff.report_common": {
        "en": "Common tracks: {count}\n",
        "ru": "Общие треки: {count}\n",
    },
    "analyzer.diff.results": {
        "en": "COMPARISON RESULTS",
        "ru": "РЕЗУЛЬТАТЫ СРАВНЕНИЯ",
    },
    "analyzer.diff.files": {
        "en": "Files:",
        "ru": "Файлы:",
    },
    "analyzer.diff.file_tracks": {
        "en": "   - {name}: {count} tracks",
        "ru": "   - {name}: {count} треков",
    },
    "analyzer.diff.stats_title": {
        "en": "Playlist statistics:",
        "ru": "Статистика по плейлистам:",
    },
    "analyzer.diff.common_tracks": {
        "en": "   - Common tracks: {count}",
        "ru": "   - Общие треки: {count}",
    },
    "analyzer.diff.unique_tracks": {
        "en": "   - Unique in {name}: {count}",
        "ru": "   - Уникальные в {name}: {count}",
    },
    "analyzer.diff.total_diffs": {
        "en": "   - Total differences: {count}",
        "ru": "   - Всего различий: {count}",
    },
    "analyzer.diff.unique_in_heading": {
        "en": "Unique in {name}:",
        "ru": "Уникальные в {name}:",
    },
    "analyzer.diff.more_tracks": {
        "en": "   ... and {count} more tracks",
        "ru": "   ... и еще {count} треков",
    },
    "analyzer.diff.report_saved": {
        "en": "Report saved to: {path}",
        "ru": "Отчет сохранен в: {path}",
    },
    "analyzer.diff.manifest_saved": {
        "en": "Diff manifest: {path}",
        "ru": "Манифест различий: {path}",
    },
    "analyzer.diff.error": {
        "en": "Error: {error}",
        "ru": "Ошибка: {error}",
    },

    "analyzer.from_diff.manifest_not_found": {
        "en": "Diff manifest not found: {path}",
        "ru": "Манифест различий не найден: {path}",
    },
    "analyzer.from_diff.run_diff_first": {
        "en": "Run menu item 4 (compare playlists) first.",
        "ru": "Сначала выполните пункт 4 (сравнение плейлистов).",
    },
    "analyzer.from_diff.manifest_read_error": {
        "en": "Failed to read diff manifest: {error}",
        "ru": "Не удалось прочитать манифест различий: {error}",
    },
    "analyzer.from_diff.no_paths": {
        "en": "No file paths found in the diff file.",
        "ru": "В файле различий не найдено путей к файлам.",
    },
    "analyzer.from_diff.identical_or_empty": {
        "en": "   Playlists are identical or no differences found: {path}",
        "ru": "   Плейлисты идентичны или различия не найдены: {path}",
    },
    "analyzer.from_diff.creating": {
        "en": "Creating playlist from {count} tracks...",
        "ru": "Создание плейлиста из {count} треков...",
    },
    "analyzer.from_diff.progress_prefix": {
        "en": "Creating playlist:",
        "ru": "Создание плейлиста:",
    },
    "analyzer.from_diff.success": {
        "en": "PLAYLIST CREATED SUCCESSFULLY",
        "ru": "ПЛЕЙЛИСТ УСПЕШНО СОЗДАН",
    },
    "analyzer.from_diff.stats": {
        "en": "STATISTICS:",
        "ru": "СТАТИСТИКА:",
    },
    "analyzer.from_diff.tracks_created": {
        "en": "   - Tracks created: {count}",
        "ru": "   - Создано треков: {count}",
    },
    "analyzer.from_diff.file_path": {
        "en": "   - File path: {path}",
        "ru": "   - Путь к файлу: {path}",
    },
    "analyzer.from_diff.first_tracks": {
        "en": "FIRST TRACKS:",
        "ru": "ПЕРВЫЕ ТРЕКИ:",
    },
    "analyzer.from_diff.more_tracks": {
        "en": "   ... and {count} more tracks",
        "ru": "   ... и еще {count} треков",
    },
    "analyzer.from_diff.file_not_created": {
        "en": "File was not created: {path}",
        "ru": "Файл не был создан: {path}",
    },
    "analyzer.from_diff.error": {
        "en": "Error creating playlist from diff: {error}",
        "ru": "Ошибка при создании плейлиста из разницы: {error}",
    },

    "analyzer.merge.empty": {
        "en": "Both playlists are empty or contain no tracks.",
        "ru": "Оба плейлиста пусты или не содержат треков.",
    },
    "analyzer.merge.progress_prefix": {
        "en": "Merging playlists:",
        "ru": "Объединение плейлистов:",
    },
    "analyzer.merge.results": {
        "en": "MERGE RESULTS",
        "ru": "РЕЗУЛЬТАТЫ ОБЪЕДИНЕНИЯ",
    },
    "analyzer.merge.files": {
        "en": "Files:",
        "ru": "Файлы:",
    },
    "analyzer.merge.merged_playlist": {
        "en": "   - Merged playlist: {count} tracks (unique)",
        "ru": "   - Объединённый плейлист: {count} треков (уникальных)",
    },
    "analyzer.merge.results_saved": {
        "en": "Results saved:",
        "ru": "Результаты сохранены:",
    },
    "analyzer.merge.new_playlist": {
        "en": "   - New playlist: {path}",
        "ru": "   - Новый плейлист: {path}",
    },
    "analyzer.merge.error": {
        "en": "Error merging playlists: {error}",
        "ru": "Ошибка при объединении плейлистов: {error}",
    },

    # --- utils.py (Statistics и чтение) ---
    "utils.read_playlist_error": {
        "en": "Error reading playlist {path}: {error}",
        "ru": "Ошибка при чтении плейлиста {path}: {error}",
    },
    "stats.not_started": {
        "en": "Error: operation was not started!",
        "ru": "Ошибка: операция не была начата!",
    },
    "stats.title": {
        "en": "OPERATION STATISTICS: {name}",
        "ru": "СТАТИСТИКА ОПЕРАЦИИ: {name}",
    },
    "stats.total_tracks": {
        "en": "Total tracks: {count}",
        "ru": "Всего треков: {count}",
    },
    "stats.broken": {
        "en": "Broken links: {count} ({pct:.1f}%)",
        "ru": "Сломанных ссылок: {count} ({pct:.1f}%)",
    },
    "stats.working": {
        "en": "Working links: {count} ({pct:.1f}%)",
        "ru": "Рабочих ссылок: {count} ({pct:.1f}%)",
    },
    "stats.not_found": {
        "en": "Missing files: {count} ({pct:.1f}%)",
        "ru": "Ненайденных файлов: {count} ({pct:.1f}%)",
    },
    "stats.found": {
        "en": "Found files: {count} ({pct:.1f}%)",
        "ru": "Найденных файлов: {count} ({pct:.1f}%)",
    },
    "stats.differences": {
        "en": "Differences found: {count}",
        "ru": "Найдено различий: {count}",
    },
    "stats.duplicates": {
        "en": "Duplicates found: {count}",
        "ru": "Найдено дубликатов: {count}",
    },
    "stats.duration": {
        "en": "Execution time: {duration} sec.",
        "ru": "Время выполнения: {duration} сек.",
    },
    "stats.print_error": {
        "en": "Error printing statistics: {error}",
        "ru": "Ошибка при выводе статистики: {error}",
    },

    # --- config_manager.py ---
    "config.creating.title": {
        "en": " CREATING CONFIGURATION FILE",
        "ru": " СОЗДАНИЕ КОНФИГУРАЦИОННОГО ФАЙЛА",
    },
    "config.file_will_be_created": {
        "en": "Configuration file will be created: {path}",
        "ru": "Конфигурационный файл будет создан: {path}",
    },
    "config.file_label": {
        "en": "Configuration file: {path}",
        "ru": "Конфигурационный файл: {path}",
    },
    "config.created_success": {
        "en": "Configuration file created successfully!",
        "ru": "Конфигурационный файл успешно создан!",
    },
    "config.path_label": {
        "en": "   Path: {path}",
        "ru": "   Путь: {path}",
    },
    "config.create_error": {
        "en": "Error creating configuration file: {error}",
        "ru": "Ошибка при создании конфигурационного файла: {error}",
    },
    "config.write_permission_dir": {
        "en": "   Make sure you have write permissions for the directory: {path}",
        "ru": "   Убедитесь, что у вас есть права на запись в директорию: {path}",
    },
    "config.help.title": {
        "en": " PATH FORMAT HELP",
        "ru": " СПРАВКА ПО ФОРМАТУ ПУТЕЙ",
    },
    "config.help.formats": {
        "en": "You can use the following path formats:",
        "ru": "Вы можете использовать следующие форматы путей:",
    },
    "config.help.absolute_title": {
        "en": "1. ABSOLUTE PATHS (recommended):",
        "ru": "1. АБСОЛЮТНЫЕ ПУТИ (рекомендуется):",
    },
    "config.help.relative_title": {
        "en": "2. RELATIVE PATHS (relative to the program):",
        "ru": "2. ОТНОСИТЕЛЬНЫЕ ПУТИ (относительно программы):",
    },
    "config.help.env_title": {
        "en": "3. ENVIRONMENT VARIABLES (Windows only):",
        "ru": "3. ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ (только Windows):",
    },
    "config.help.network_title": {
        "en": "4. NETWORK PATHS (Windows):",
        "ru": "4. СЕТЕВЫЕ ПУТИ (Windows):",
    },
    "config.help.absolute_win1": {
        "en": "   - Windows: C:/Users/Name/Music/playlist.xspf",
        "ru": "   - Windows: C:/Users/Имя/Музыка/playlist.xspf",
    },
    "config.help.absolute_win2": {
        "en": "   - Windows: D:\\Music\\Playlists\\playlist.xspf",
        "ru": "   - Windows: D:\\Музыка\\Плейлисты\\playlist.xspf",
    },
    "config.help.absolute_posix": {
        "en": "   - Linux/Mac: /home/user/music/playlist.xspf",
        "ru": "   - Linux/Mac: /home/user/music/playlist.xspf",
    },
    "config.help.relative_1": {
        "en": "   - playlists/playlist.xspf",
        "ru": "   - playlists/playlist.xspf",
    },
    "config.help.relative_2": {
        "en": "   - ../playlists/playlist.xspf",
        "ru": "   - ../playlists/playlist.xspf",
    },
    "config.help.relative_3": {
        "en": "   - ./playlist.xspf",
        "ru": "   - ./playlist.xspf",
    },
    "config.help.env_1": {
        "en": "   - %USERPROFILE%/Music/playlist.xspf",
        "ru": "   - %USERPROFILE%/Music/playlist.xspf",
    },
    "config.help.env_2": {
        "en": "   - %APPDATA%/playlist.xspf",
        "ru": "   - %APPDATA%/playlist.xspf",
    },
    "config.help.network_1": {
        "en": "   - //server/share/playlist.xspf",
        "ru": "   - //server/share/playlist.xspf",
    },
    "config.help.network_2": {
        "en": "   - \\\\server\\share\\playlist.xspf",
        "ru": "   - \\\\server\\share\\playlist.xspf",
    },
    "config.help.advice": {
        "en": "Tip: Use absolute paths for reliability!",
        "ru": "Совет: Используйте абсолютные пути для надежности!",
    },
    "config.load_not_found": {
        "en": "Configuration file not found: {path}",
        "ru": "Конфигурационный файл не найден: {path}",
    },
    "config.missing_section": {
        "en": "Configuration file is missing section: [{section}]",
        "ru": "В конфигурационном файле отсутствует секция: [{section}]",
    },
    "config.loaded_from": {
        "en": "Configuration loaded from: {path}",
        "ru": "Конфигурация загружена из: {path}",
    },
    "config.read_error": {
        "en": "Error reading configuration file: {error}",
        "ru": "Ошибка при чтении конфигурационного файла: {error}",
    },
    "config.check_syntax": {
        "en": "   Check the config.ini syntax",
        "ru": "   Проверьте синтаксис файла config.ini",
    },
    "config.unexpected_load_error": {
        "en": "Unexpected error loading configuration: {error}",
        "ru": "Неожиданная ошибка при загрузке конфигурации: {error}",
    },
    "config.saved_to": {
        "en": "Configuration saved to: {path}",
        "ru": "Конфигурация сохранена в: {path}",
    },
    "config.save_error": {
        "en": "Error saving configuration: {error}",
        "ru": "Ошибка при сохранении конфигурации: {error}",
    },
    "config.dir_created": {
        "en": "Created directory: {path}",
        "ru": "Создана директория: {path}",
    },
    "config.dir_create_failed": {
        "en": "Failed to create directory {path}: {error}",
        "ru": "Не удалось создать директорию {path}: {error}",
    },
    "config.actions_title": {
        "en": "Available actions:",
        "ru": "Доступные действия:",
    },
    "config.action.edit": {
        "en": "1. Edit a specific parameter",
        "ru": "1. Изменить конкретный параметр",
    },
    "config.action.show": {
        "en": "2. Show all parameters",
        "ru": "2. Показать все параметры",
    },
    "config.action.defaults": {
        "en": "6. Restore default settings",
        "ru": "6. Восстановить значения по умолчанию",
    },
    "config.action.toggle_paths": {
        "en": "4. Toggle path display mode (absolute/relative)",
        "ru": "4. Переключить режим отображения путей (абсолютные/относительные)",
    },
    "config.action.path_help": {
        "en": "5. Show path format help",
        "ru": "5. Показать справку по формату путей",
    },
    "config.action.save": {
        "en": "7. Save and exit",
        "ru": "7. Сохранить и выйти",
    },
    "config.action.exit_no_save": {
        "en": "8. Exit without saving",
        "ru": "8. Выйти без сохранения",
    },
    "config.action.toggle_language": {
        "en": "3. Change interface language (English/Russian)",
        "ru": "3. Сменить язык интерфейса (English/Русский)",
    },
    "config.edit.choose_action": {
        "en": "Choose an action (1-8): ",
        "ru": "Выберите действие (1-8): ",
    },
    "config.edit.saved": {
        "en": "Changes saved!",
        "ru": "Изменения сохранены!",
    },
    "config.edit.not_saved": {
        "en": "Changes not saved.",
        "ru": "Изменения не сохранены.",
    },
    "config.edit.invalid_choice": {
        "en": "Invalid choice. Please choose 1 to 8.",
        "ru": "Неверный выбор. Пожалуйста, выберите от 1 до 8.",
    },
    "config.edit.cancelled": {
        "en": "Editing cancelled.",
        "ru": "Отмена редактирования.",
    },
    "config.edit.error": {
        "en": "Error: {error}",
        "ru": "Ошибка: {error}",
    },
    "config.param.title": {
        "en": " EDIT PARAMETER",
        "ru": " ИЗМЕНЕНИЕ ПАРАМЕТРА",
    },
    "config.param.no_sections": {
        "en": "No sections in configuration.",
        "ru": "В конфигурации нет секций.",
    },
    "config.param.sections_title": {
        "en": "Available sections:",
        "ru": "Доступные секции:",
    },
    "config.param.choose_section": {
        "en": "Choose section number (or 0 to cancel): ",
        "ru": "Выберите номер секции (или 0 для отмены): ",
    },
    "config.param.invalid_section": {
        "en": "Invalid section number.",
        "ru": "Неверный номер секции.",
    },
    "config.param.section_params": {
        "en": "Parameters in section [{section}]:",
        "ru": "Параметры в секции [{section}]:",
    },
    "config.param.no_params": {
        "en": "No parameters in this section.",
        "ru": "В этой секции нет параметров.",
    },
    "config.param.choose_param": {
        "en": "Choose parameter number (or 0 to cancel): ",
        "ru": "Выберите номер параметра (или 0 для отмены): ",
    },
    "config.param.invalid_param": {
        "en": "Invalid parameter number.",
        "ru": "Неверный номер параметра.",
    },
    "config.param.current_value": {
        "en": "Current value: {value}",
        "ru": "Текущее значение: {value}",
    },
    "config.param.enter_value": {
        "en": "Enter new value for '{key}' (Enter - keep unchanged): ",
        "ru": "Введите новое значение для '{key}' (Enter - оставить без изменений): ",
    },
    "config.param.unchanged": {
        "en": "Value unchanged.",
        "ru": "Значение не изменено.",
    },
    "config.param.changed": {
        "en": "Parameter '{key}' changed.",
        "ru": "Параметр '{key}' изменен.",
    },
    "config.param.path_mode_changed": {
        "en": "Path display mode changed.",
        "ru": "Режим отображения путей изменен.",
    },
    "config.param.reload_needed": {
        "en": "Reload configuration to apply changes.",
        "ru": "Для применения изменений перезагрузите конфигурацию.",
    },
    "config.param.enter_number": {
        "en": "Please enter a number.",
        "ru": "Пожалуйста, введите число.",
    },
    "config.current.title": {
        "en": " CURRENT CONFIGURATION",
        "ru": " ТЕКУЩАЯ КОНФИГУРАЦИЯ",
    },
    "config.current.display_mode": {
        "en": "Path display mode: {mode}",
        "ru": "Режим отображения путей: {mode}",
    },
    "config.mode.absolute": {
        "en": "ABSOLUTE",
        "ru": "АБСОЛЮТНЫЕ",
    },
    "config.mode.relative": {
        "en": "RELATIVE",
        "ru": "ОТНОСИТЕЛЬНЫЕ",
    },
    "config.defaults.title": {
        "en": " RESTORE DEFAULT SETTINGS",
        "ru": " ВОССТАНОВЛЕНИЕ НАСТРОЕК ПО УМОЛЧАНИЮ",
    },
    "config.defaults.warning": {
        "en": "All your settings will be reset to defaults.",
        "ru": "Все ваши настройки будут сброшены к значениям по умолчанию.",
    },
    "config.defaults.confirm": {
        "en": "Continue? (y/N): ",
        "ru": "Продолжить? (д/Н): ",
    },
    "config.defaults.done": {
        "en": "Configuration reset to defaults!",
        "ru": "Конфигурация сброшена к значениям по умолчанию!",
    },
    "config.defaults.save_hint": {
        "en": "Do not forget to save changes (option 7 in the edit menu).",
        "ru": "Не забудьте сохранить изменения (пункт 7 в меню редактирования).",
    },
    "config.defaults.cancelled": {
        "en": "Operation cancelled.",
        "ru": "Отмена операции.",
    },
    "config.path_mode.changed": {
        "en": "Path display mode changed.",
        "ru": "Режим отображения путей изменен.",
    },
    "config.path_mode.now": {
        "en": "Paths will now be displayed as: {mode}",
        "ru": "Теперь пути будут отображаться как: {mode}",
    },
    "config.path_mode.save_reload": {
        "en": "The change will take effect after saving and reloading the configuration.",
        "ru": "Изменение вступит в силу после сохранения и перезагрузки конфигурации.",
    },
    "config.path_mode.error": {
        "en": "Error changing mode: {error}",
        "ru": "Ошибка при изменении режима: {error}",
    },
    "config.language.current": {
        "en": "Interface language: {language}",
        "ru": "Язык интерфейса: {language}",
    },
    "config.language.changed": {
        "en": "Interface language changed to: {language}",
        "ru": "Язык интерфейса изменен на: {language}",
    },
    "config.language.en": {
        "en": "English",
        "ru": "English",
    },
    "config.language.ru": {
        "en": "Russian",
        "ru": "Русский",
    },
    "config.language.save_hint": {
        "en": "Save the configuration to keep this language.",
        "ru": "Сохраните конфигурацию, чтобы закрепить язык.",
    },

    # --- CLI ---
    "cli.description": {
        "en": "XSPF Playlist Tool: diagnose and repair XSPF playlists (VLC).",
        "ru": "XSPF Playlist Tool: диагностика и ремонт XSPF-плейлистов (VLC).",
    },
    "cli.usage.epilog": {
        "en": (
            "Without a command, the interactive menu opens. You can pass up to two playlist "
            "paths to open the menu with those playlists pre-selected."
        ),
        "ru": (
            "Без команды открывается интерактивное меню. Можно передать до двух путей к "
            "плейлистам, чтобы открыть меню с ними."
        ),
    },
    "cli.command.analyze.help": {
        "en": "Analyze broken links in a playlist",
        "ru": "Анализ сломанных ссылок в плейлисте",
    },
    "cli.command.replace_simple.help": {
        "en": "Replace the base folder for all tracks",
        "ru": "Простая замена базового пути для всех треков",
    },
    "cli.command.replace_smart.help": {
        "en": "Find files by name recursively and update paths",
        "ru": "Рекурсивный поиск файлов по имени и обновление путей",
    },
    "cli.command.diff.help": {
        "en": "Compare two playlists and write a report + manifest",
        "ru": "Сравнить два плейлиста и записать отчёт + манифест",
    },
    "cli.command.from_diff.help": {
        "en": "Create a playlist from the latest diff manifest",
        "ru": "Создать плейлист из последнего манифеста различий",
    },
    "cli.command.merge.help": {
        "en": "Merge two playlists without duplicates",
        "ru": "Объединить два плейлиста без дубликатов",
    },
    "cli.arg.playlist": {
        "en": "Path to the XSPF playlist",
        "ru": "Путь к XSPF-плейлисту",
    },
    "cli.arg.playlist1": {
        "en": "Path to the first XSPF playlist",
        "ru": "Путь к первому XSPF-плейлисту",
    },
    "cli.arg.playlist2": {
        "en": "Path to the second XSPF playlist",
        "ru": "Путь ко второму XSPF-плейлисту",
    },
    "cli.arg.new_dir": {
        "en": "New base folder for the tracks",
        "ru": "Новая базовая папка для треков",
    },
    "cli.arg.music_dir": {
        "en": "Folder to search files in (recursively)",
        "ru": "Папка для рекурсивного поиска файлов",
    },
    "cli.arg.output": {
        "en": "Output XSPF path",
        "ru": "Путь для выходного XSPF",
    },
    "cli.arg.report": {
        "en": "Report path",
        "ru": "Путь к отчёту",
    },
    "cli.arg.output_dir": {
        "en": "Directory for edited playlists and reports",
        "ru": "Директория для отредактированных плейлистов и отчётов",
    },
    "cli.arg.not_found": {
        "en": "Path to the not-found report",
        "ru": "Путь к отчёту о ненайденных файлах",
    },
    "cli.arg.diff_file": {
        "en": "Path to the diff text report (default: from config)",
        "ru": "Путь к текстовому отчёту различий (по умолчанию из конфига)",
    },
    "cli.arg.playlists": {
        "en": "Up to two playlist paths for the interactive menu",
        "ru": "До двух путей к плейлистам для интерактивного меню",
    },
    "cli.arg.lang": {
        "en": "Interface language for this run",
        "ru": "Язык интерфейса на этот запуск",
    },
    "cli.arg.no_color": {
        "en": "Disable colored output",
        "ru": "Отключить цветной вывод",
    },
    "cli.arg.version": {
        "en": "Show program version and exit",
        "ru": "Показать версию программы и выйти",
    },
    "cli.version_line": {
        "en": "XSPF Playlist Tool {version}",
        "ru": "XSPF Playlist Tool {version}",
    },
    "cli.error.argument": {
        "en": "argument error: {error}",
        "ru": "ошибка аргументов: {error}",
    },
    "cli.error.file_not_found": {
        "en": "File not found: {path}",
        "ru": "Файл не найден: {path}",
    },
    "cli.error.dir_not_found": {
        "en": "Directory not found: {path}",
        "ru": "Директория не найдена: {path}",
    },
    "cli.error.operation_failed": {
        "en": "Operation failed: {operation}",
        "ru": "Операция не выполнена: {operation}",
    },
    "cli.error.unexpected": {
        "en": "Unexpected error: {error}",
        "ru": "Непредвиденная ошибка: {error}",
    },
    "cli.done": {
        "en": "Done.",
        "ru": "Готово.",
    },
    "cli.language.invalid": {
        "en": "Unsupported language '{language}', falling back to '{fallback}'.",
        "ru": "Неподдерживаемый язык '{language}', используется '{fallback}'.",
    },
}


_current_language: str = DEFAULT_LANGUAGE


def normalize_language(language: Any) -> str:
    """Приводит код языка к поддерживаемому значению, иначе возвращает язык по умолчанию."""
    if isinstance(language, str):
        normalized = language.strip().lower()
        if normalized in SUPPORTED_LANGUAGES:
            return normalized
    return DEFAULT_LANGUAGE


def set_language(language: Any) -> str:
    """Устанавливает текущий язык интерфейса и возвращает нормализованный код."""
    global _current_language
    _current_language = normalize_language(language)
    return _current_language


def get_language() -> str:
    """Возвращает текущий код языка интерфейса."""
    return _current_language


def language_name(language: str | None = None) -> str:
    """Возвращает человекочитаемое название языка на текущем языке интерфейса."""
    code = normalize_language(language if language is not None else _current_language)
    return t(f"config.language.{code}")


def t(key: str, /, **kwargs: Any) -> str:
    """Возвращает переведённую строку по ключу и подставляет параметры."""
    entry = _MESSAGES.get(key)
    if entry is None:
        return key

    text = entry.get(_current_language) or entry.get(DEFAULT_LANGUAGE) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text
