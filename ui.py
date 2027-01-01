"""
Модуль для централизованного управления пользовательским интерфейсом (UI)
в консольном приложении XSPF Playlist Tool.
Содержит функции для вывода заголовков, сообщений, прогресс-баров и т.д.
"""

import datetime
import os
import sys
from typing import List

import console
import i18n
import styling_constants as sc
from config import (
    config_manager,
    get_broken_links_dir,
    get_diff_playlist_path,
    get_directory_path,
    get_first_playlist_path,
    get_new_path,
    get_not_found_path,
    get_playlists_dir,
    get_playlists_edited_dir,
    get_saved_file_path,
    get_second_playlist_path,
    get_xspf_diff_path,
)


# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---


def color_text(text: str, color_code: str) -> str:
    """Добавляет цвет к тексту (с учётом автоотключения цветов)."""
    return console.colorize(text, color_code)


def clear_screen():
    """Очищает экран консоли."""
    os.system('cls' if os.name == 'nt' else 'clear')


def _display_path(section: str, option: str) -> str:
    """Возвращает путь для показа с учётом режима отображения."""
    return config_manager.get_display_path(section, option)


# --- ФУНКЦИИ ВЫВОДА ---

def print_header() -> None:
    """Вывод заголовка программы."""
    clear_screen()

    header_style = console.Style.HEADER
    print(console.colorize("=" * sc.PROGRAM_HEADER_WIDTH, header_style))
    print(console.colorize("XSPF PLAYLIST TOOL".center(sc.PROGRAM_HEADER_WIDTH), header_style))
    print(console.colorize("=" * sc.PROGRAM_HEADER_WIDTH, header_style))

    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(color_text(
        i18n.t("ui.header.version", version=sc.APP_VERSION, time=current_time),
        sc.Color.DIM,
    ))
    print(color_text(
        i18n.t("ui.directory_line", path=config_manager.exe_dir),
        sc.Color.DIM,
    ))
    print()


def print_section(title: str, color: str = sc.Color.CYAN) -> None:
    """Печатает секцию с заголовком."""
    console.print_section(title, color or console.Style.HEADER,
                          width=sc.PROGRAM_HEADER_WIDTH)


def print_table(data: List[List[str]], headers: List[str] = None,
                col_widths: List[int] = None, colors: List[str] = None) -> None:
    """Печатает таблицу."""
    if not data:
        return

    # Определяем ширины колонок
    if col_widths is None:
        col_widths = []
        for i in range(len(data[0])):
            col_width = max(len(str(row[i])) for row in data)
            if headers and i < len(headers):
                col_width = max(col_width, len(headers[i]))
            col_widths.append(col_width + 2)  # +2 для отступов

    if colors is None:
        colors = [sc.Color.WHITE] * len(data[0])

    # Заголовок
    if headers:
        header_line = "  "
        for i, header in enumerate(headers):
            if i < len(col_widths):
                header_line += color_text(f"{header:<{col_widths[i]}}", sc.Color.CYAN + sc.Color.BOLD)
        print(header_line)

        separator_line = "  " + "-" * (sum(col_widths) + len(col_widths) - 2)
        print(color_text(separator_line, sc.Color.DIM))

    # Данные
    for row in data:
        row_line = "  "
        for i, cell in enumerate(row):
            if i < len(col_widths) and i < len(colors):
                cell_str = str(cell)
                if len(cell_str) > col_widths[i] - 2:
                    cell_str = cell_str[:col_widths[i] - 5] + "..."
                row_line += color_text(f"{cell_str:<{col_widths[i]}}", colors[i])
        print(row_line)


def print_menu_item(number: str, title: str, description: str = "",
                    title_color: str = sc.Color.WHITE) -> None:
    """Печатает пункт меню."""
    number_text = color_text(f"{number}.", sc.Color.CYAN + sc.Color.BOLD)
    title_text = color_text(title, title_color)

    if description:
        print(f"  {number_text} {title_text}")
        # Перенос описания на следующую строку с отступом
        desc_lines = description.split('\n')
        for line in desc_lines:
            print(color_text(f"      {line}", sc.Color.DIM))
    else:
        print(f"  {number_text} {title_text}")


def show_operation_header(operation_name: str, description: str = "") -> None:
    """Показывает заголовок для операции."""
    print_header()
    print(color_text("=" * sc.PROGRAM_HEADER_WIDTH, sc.Color.BRIGHT_CYAN + sc.Color.BOLD))
    print(color_text(
        "  " + i18n.t("ui.operation_prefix", name=operation_name),
        sc.Color.BRIGHT_CYAN + sc.Color.BOLD,
    ))

    if description:
        print(color_text(f"  {description}", sc.Color.DIM))

    print(color_text("=" * sc.PROGRAM_HEADER_WIDTH, sc.Color.BRIGHT_CYAN + sc.Color.BOLD))
    print()


def show_operation_result(operation_name: str, result_data: dict) -> None:
    """Показывает результаты операции."""
    print()
    print(color_text("=" * sc.PROGRAM_HEADER_WIDTH, sc.Color.BRIGHT_GREEN + sc.Color.BOLD))
    print(color_text(
        "  " + i18n.t("ui.results_prefix", name=operation_name),
        sc.Color.BRIGHT_GREEN + sc.Color.BOLD,
    ))
    print(color_text("=" * sc.PROGRAM_HEADER_WIDTH, sc.Color.BRIGHT_GREEN + sc.Color.BOLD))

    # Статистика
    if 'total' in result_data:
        print("\n" + color_text(i18n.t("ui.statistics"), sc.Color.BOLD))
        print(i18n.t("ui.total_files", total=result_data['total']))

    if 'success' in result_data:
        success_color = sc.Color.GREEN if result_data['success'] > 0 else sc.Color.YELLOW
        print(i18n.t('ui.success_count',
                     success=color_text(str(result_data['success']), success_color)))

    if 'failed' in result_data:
        if result_data['failed'] > 0:
            failed_text = color_text(str(result_data['failed']), sc.Color.RED)
        else:
            failed_text = color_text('0', sc.Color.GREEN)
        print(i18n.t('ui.failed_count', failed=failed_text))

    if 'percentage' in result_data:
        percentage = result_data['percentage']
        # Используем константы для порогов
        if percentage >= 80:
            color = sc.Color.GREEN
        elif percentage >= 50:
            color = sc.Color.YELLOW
        else:
            color = sc.Color.RED
        print(i18n.t("ui.success_rate",
                     percentage=percentage).replace(
            f"{percentage:.1f}%",
            color_text(f"{percentage:.1f}%", color),
        ))

    # Время выполнения
    if 'time' in result_data:
        print("\n" + color_text(i18n.t("ui.execution_time"), sc.Color.BOLD))
        print(i18n.t("ui.seconds", seconds=result_data['time']))

    # Файлы
    if 'output_file' in result_data:
        print("\n" + color_text(i18n.t("ui.result_saved"), sc.Color.BOLD))
        output_path = result_data['output_file']
        if len(output_path) > sc.MAX_ITEM_DISPLAY_LENGTH:
            output_path = "..." + output_path[-sc.MAX_ITEM_DISPLAY_TRUNCATED_LENGTH:]
        print(f"  {output_path}")

    if 'report_file' in result_data:
        print(color_text(i18n.t("ui.report_created"), sc.Color.BOLD))
        report_path = result_data['report_file']
        if len(report_path) > sc.MAX_ITEM_DISPLAY_LENGTH:
            report_path = "..." + report_path[-sc.MAX_ITEM_DISPLAY_TRUNCATED_LENGTH:]
        print(f"  {report_path}")

    # Дополнительная информация
    if 'info' in result_data:
        for info_item in result_data['info']:
            print("\n" + color_text(info_item['title'] + ':', sc.Color.BOLD))
            if isinstance(info_item['content'], list):
                for i, item in enumerate(info_item['content'][:sc.MAX_INFO_ITEMS_TO_SHOW], 1):
                    item_display = str(item)
                    if len(item_display) > sc.MAX_ITEM_DISPLAY_LENGTH:
                        item_display = item_display[:sc.MAX_ITEM_DISPLAY_TRUNCATED_LENGTH] + "..."
                    print(f"  {i}. {item_display}")
                if len(info_item['content']) > sc.MAX_INFO_ITEMS_TO_SHOW:
                    print("  " + i18n.t(
                        "ui.more_items",
                        count=len(info_item['content']) - sc.MAX_INFO_ITEMS_TO_SHOW,
                    ))
            else:
                print(f"  {info_item['content']}")

    print()
    print(color_text("=" * sc.PROGRAM_HEADER_WIDTH, sc.Color.BRIGHT_GREEN + sc.Color.BOLD))


def show_message(message: str, msg_type: str = "info") -> None:
    """Показывает сообщение целиком в цвете, соответствующем его типу."""
    if msg_type == "error":
        prefix = i18n.t("ui.error_prefix")
        color = console.Style.ERROR_BOLD
    elif msg_type == "success":
        prefix = i18n.t("ui.success_prefix")
        color = console.Style.SUCCESS
    elif msg_type == "warning":
        prefix = i18n.t("ui.warning_prefix")
        color = console.Style.WARNING
    else:
        prefix = i18n.t("ui.info_prefix")
        color = console.Style.INFO

    print()
    print(console.colorize(f"{prefix}{message}", color))


def show_progress(current: int, total: int, prefix: str = "", suffix: str = "") -> None:
    """Показывает прогресс-бар."""
    bar_length = sc.PROGRESS_BAR_LENGTH
    filled_length = int(bar_length * current // total) if total else 0
    bar = '#' * filled_length + '-' * (bar_length - filled_length)
    percent = 100 * current / total if total else 0

    # Очищаем строку
    sys.stdout.write('\r')
    sys.stdout.write(f"{prefix} [{bar}] {percent:.1f}% {suffix}")
    sys.stdout.flush()

    if current == total:
        print()  # Новая строка после завершения


def goodbye_msg(message: str) -> None:
    """Вывод прощального сообщения с текущей датой и временем."""
    current_time = datetime.datetime.now()
    formatted_time = current_time.strftime("%Y-%m-%d %H:%M:%S")

    print()
    print(console.colorize(message, console.Style.INFO))
    print(console.colorize(i18n.t("goodbye.date_time", time=formatted_time),
                           console.Style.DIM))
    console.print_rule(sc.RESULT_SEPARATOR_WIDTH)


def print_simple(text: str) -> None:
    """Печатает простой текст."""
    print(text)


def print_empty_line() -> None:
    """Печатает пустую строку."""
    print()


def input_with_prompt(prompt: str) -> str:
    """Выводит приглашение и возвращает ввод пользователя."""
    return input(prompt)


# --- ФУНКЦИИ ИНТЕРАКТИВНОГО ИНТЕРФЕЙСА ---

def display_menu() -> None:
    """Отображение меню программы."""
    print_header()

    # Текущие пути
    print_section(i18n.t("ui.current_paths"), sc.Color.CYAN)

    first_display = _display_path(sc.SECTION_PATHS, sc.PARAM_FIRST_PLAYLIST)
    second_display = _display_path(sc.SECTION_PATHS, sc.PARAM_SECOND_PLAYLIST)

    exists1 = os.path.exists(get_first_playlist_path())
    exists2 = os.path.exists(get_second_playlist_path())

    paths_data = [
        ("*", i18n.t("ui.main_playlist"), first_display, exists1),
        ("*", i18n.t("ui.second_playlist"), second_display, exists2),
    ]

    for icon, name, path, exists in paths_data:
        status = color_text("[OK]", sc.Color.GREEN) if exists else color_text("[X]", sc.Color.RED)
        path_display = path
        if len(path_display) > sc.MAX_PATH_DISPLAY_LENGTH:
            path_display = "..." + path_display[-sc.MAX_PATH_DISPLAY_TRUNCATED_LENGTH:]
        print(f"  {icon} {color_text(name, sc.Color.CYAN)}: {path_display} {status}")

    # Проверка файлов

    if not exists1 or not exists2:
        print_empty_line()
        print(color_text(i18n.t("ui.warning_prefix"), sc.Color.YELLOW + sc.Color.BOLD))
        if not exists1:
            print(color_text("  - " + i18n.t("ui.main_playlist_not_found"), sc.Color.YELLOW))
        if not exists2:
            print(color_text("  - " + i18n.t("ui.second_playlist_not_found"), sc.Color.YELLOW))
        print(color_text("  " + i18n.t("ui.use_item_zero"), sc.Color.DIM))

    # Меню
    print_section(i18n.t("ui.menu"), sc.Color.CYAN)

    menu_items = [
        ("0", i18n.t("ui.menu.0.title"), i18n.t("ui.menu.0.desc"),
         sc.Color.YELLOW + sc.Color.BOLD),
        ("1", i18n.t("ui.menu.1.title"), i18n.t("ui.menu.1.desc"), sc.Color.WHITE),
        ("2", i18n.t("ui.menu.2.title"), i18n.t("ui.menu.2.desc"), sc.Color.WHITE),
        ("3", i18n.t("ui.menu.3.title"), i18n.t("ui.menu.3.desc"), sc.Color.WHITE),
        ("4", i18n.t("ui.menu.4.title"), i18n.t("ui.menu.4.desc"), sc.Color.WHITE),
        ("5", i18n.t("ui.menu.5.title"), i18n.t("ui.menu.5.desc"), sc.Color.WHITE),
        ("6", i18n.t("ui.menu.6.title"), i18n.t("ui.menu.6.desc"), sc.Color.WHITE),
        ("7", i18n.t("ui.menu.7.title"), i18n.t("ui.menu.7.desc"), sc.Color.WHITE),
        ("8", i18n.t("ui.menu.8.title"), i18n.t("ui.menu.8.desc"), sc.Color.WHITE),
        ("9", i18n.t("ui.menu.9.title"), i18n.t("ui.menu.9.desc"),
         sc.Color.RED + sc.Color.BOLD),
    ]

    for number, title, description, color in menu_items:
        print_menu_item(number, title, description, color)

    print_empty_line()
    print(color_text("=" * sc.PROGRAM_HEADER_WIDTH, sc.Color.CYAN + sc.Color.BOLD))


def get_user_choice() -> int:
    """Получение выбора пользователя."""
    while True:
        try:
            choice_str = input_with_prompt(color_text(
                "\n" + i18n.t("ui.choose_option"),
                sc.Color.YELLOW + sc.Color.BOLD,
            )).strip()

            if not choice_str:
                show_message(i18n.t("ui.enter_number"), "error")
                continue

            choice = int(choice_str)
            if 0 <= choice <= 9:
                return choice
            else:
                show_message(i18n.t("ui.enter_number_0_9"), "error")
        except ValueError:
            show_message(i18n.t("ui.enter_valid_number"), "error")


def show_current_settings() -> None:
    """Показывает текущие настройки программы."""
    print_header()
    print_section(i18n.t("ui.current_settings"), sc.Color.CYAN)

    # Информация о программе
    print(f"{color_text('*', sc.Color.CYAN)} {color_text(i18n.t('ui.program_directory') + ':', sc.Color.DIM)}")
    print(f"  {config_manager.exe_dir}")

    print(f"{color_text('*', sc.Color.CYAN)} {color_text(i18n.t('ui.config_file'), sc.Color.DIM)}")
    print(f"  {config_manager.config_path}")

    # Функция для печати таблицы с полными путями (внутри show_current_settings)
    def print_table_with_full_paths(title, headers, data, col_widths):
        """Печатает таблицу с полными путями (без обрезки)."""
        print_section(title, sc.Color.CYAN)

        # Рассчитываем максимальные длины
        max_lengths = [col_widths[i] for i in range(len(headers))]

        # Находим максимальную длину данных в каждой колонке
        for i in range(len(headers)):
            for row in data:
                cell_len = len(str(row[i]))
                if cell_len > max_lengths[i]:
                    max_lengths[i] = cell_len

        # Увеличиваем ширину колонок, чтобы вместить данные
        adjusted_widths = []
        for i, width in enumerate(col_widths):
            adjusted_widths.append(max(width, max_lengths[i] + 2))

        table_width = sum(adjusted_widths) + len(adjusted_widths) + 1

        # Верхняя рамка
        print("+" + "-" * (table_width - 2) + "+")

        # Заголовки (центрированные)
        header_line = "|"
        for i, header in enumerate(headers):
            padding = adjusted_widths[i] - len(header)
            left_pad = padding // 2
            right_pad = padding - left_pad
            centered = " " * left_pad + header + " " * right_pad
            header_line += color_text(centered, sc.Color.CYAN + sc.Color.BOLD) + "|"
        print(header_line)

        # Разделитель
        separator = "+"
        for width in adjusted_widths:
            separator += "-" * width + "+"
        print(separator)

        # Данные (полные пути без обрезки)
        for row in data:
            row_line = "|"
            for i, cell in enumerate(row):
                cell_text = str(cell)

                # Добавляем цвет
                if i == 0:  # Первая колонка - названия
                    colored_cell = color_text(cell_text.ljust(adjusted_widths[i]), sc.Color.WHITE)
                elif "[OK]" in cell_text:
                    colored_cell = color_text(cell_text.ljust(adjusted_widths[i]), sc.Color.GREEN)
                elif "[X]" in cell_text:
                    colored_cell = color_text(cell_text.ljust(adjusted_widths[i]), sc.Color.RED)
                elif "[?]" in cell_text:
                    colored_cell = color_text(cell_text.ljust(adjusted_widths[i]), sc.Color.YELLOW)
                elif "[-]" in cell_text:
                    colored_cell = color_text(cell_text.ljust(adjusted_widths[i]), sc.Color.DIM)
                else:
                    colored_cell = cell_text.ljust(adjusted_widths[i])

                row_line += colored_cell + "|"

            print(row_line)

        # Нижняя рамка
        print("+" + "-" * (table_width - 2) + "+")

    # ПУТИ
    paths_info = [
        (i18n.t("ui.main_playlist"), get_first_playlist_path(),
         _display_path(sc.SECTION_PATHS, sc.PARAM_FIRST_PLAYLIST)),
        (i18n.t("ui.second_playlist"), get_second_playlist_path(),
         _display_path(sc.SECTION_PATHS, sc.PARAM_SECOND_PLAYLIST)),
        (i18n.t("ui.diff_playlist"), get_diff_playlist_path(),
         _display_path(sc.SECTION_PATHS, sc.PARAM_DIFF_PLAYLIST)),
        (i18n.t("ui.replacement_path"), get_new_path(),
         _display_path(sc.SECTION_PATHS, sc.PARAM_NEW_PATH)),
        (i18n.t("ui.search_directory"), get_directory_path(),
         _display_path(sc.SECTION_PATHS, sc.PARAM_DIRECTORY_PATH)),
    ]

    paths_data = []
    for name, path, display in paths_info:
        if os.path.exists(path):
            status = i18n.t("ui.status_exists")
        elif path:
            status = i18n.t("ui.status_not_checked")
        else:
            status = i18n.t("ui.status_not_set")

        path_display = display if path else i18n.t("ui.not_set")
        paths_data.append([name, path_display, status])

    print_table_with_full_paths(
        i18n.t("ui.paths_table"),
        [i18n.t("ui.parameter"), i18n.t("ui.path"), i18n.t("ui.status")],
        paths_data,
        [20, 80, 20],
    )

    # ФАЙЛЫ ОТЧЕТОВ
    report_files = [
        (i18n.t("ui.broken_links_report"), get_saved_file_path(),
         _display_path(sc.SECTION_FILES, sc.PARAM_SAVED_FILE)),
        (i18n.t("ui.diff_file"), get_xspf_diff_path(),
         _display_path(sc.SECTION_FILES, sc.PARAM_XSPF_DIFF)),
        (i18n.t("ui.not_found_report"), get_not_found_path(),
         _display_path(sc.SECTION_FILES, sc.PARAM_NOT_FOUND)),
    ]

    reports_data = []
    for name, path, display in report_files:
        path_display = display if path else i18n.t("ui.not_set")
        reports_data.append([name, path_display])

    print_table_with_full_paths(
        i18n.t("ui.reports_table"),
        [i18n.t("ui.report_type"), i18n.t("ui.path")],
        reports_data,
        [30, 90],
    )

    # ДИРЕКТОРИИ
    directories = [
        (i18n.t("ui.playlists_dir"), get_playlists_dir(),
         _display_path(sc.SECTION_DIRECTORIES, sc.PARAM_PLAYLISTS_DIR)),
        (i18n.t("ui.playlists_edited_dir"), get_playlists_edited_dir(),
         _display_path(sc.SECTION_DIRECTORIES, sc.PARAM_PLAYLISTS_EDITED_DIR)),
        (i18n.t("ui.broken_links_dir"), get_broken_links_dir(),
         _display_path(sc.SECTION_DIRECTORIES, sc.PARAM_BROKEN_LINKS_DIR)),
    ]

    dirs_data = []
    for name, path, display in directories:
        if os.path.exists(path):
            status = i18n.t("ui.status_exists")
        else:
            status = i18n.t("ui.status_not_found_f")

        path_display = display if path else i18n.t("ui.not_set_f")
        dirs_data.append([name, path_display, status])

    print_table_with_full_paths(
        i18n.t("ui.directories_table"),
        [i18n.t("ui.directory"), i18n.t("ui.path"), i18n.t("ui.status")],
        dirs_data,
        [20, 80, 20],
    )

    # Статистика
    print_section(i18n.t("ui.statistics_title"), sc.Color.CYAN)

    existing_dirs = sum(1 for _, path, _ in directories if os.path.exists(path))
    existing_files = sum(1 for _, path, _ in paths_info[:2] if os.path.exists(path))

    # Простая таблица для статистики
    stats_width = sc.STATS_TABLE_WIDTH
    print("+" + "-" * (stats_width - 2) + "+")
    print("|" + color_text(i18n.t("ui.statistics_title").center(stats_width - 2),
                           sc.Color.CYAN + sc.Color.BOLD) + "|")
    print("+" + "-" * (stats_width - 2) + "+")
    print(f"| {color_text(i18n.t('ui.directories_stat'), sc.Color.WHITE):<20} {existing_dirs}/{len(directories):<16}       |")
    print(f"| {color_text(i18n.t('ui.playlists_stat'), sc.Color.WHITE):<20} {existing_files}/2{'':<15}       |")
    print("+" + "-" * (stats_width - 2) + "+")

    if existing_dirs < len(directories):
        print(color_text("\n[!] " + i18n.t("ui.some_dirs_missing"), sc.Color.YELLOW))
        print(color_text("   " + i18n.t("ui.dirs_created_when_needed"), sc.Color.DIM))

    print_empty_line()
    input_with_prompt(color_text(i18n.t("common.press_enter"), sc.Color.DIM))
