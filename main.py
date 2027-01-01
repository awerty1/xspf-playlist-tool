"""
Главный файл для запуска программы работы с XSPF плейлистами.
"""

import ctypes
import os
import sys
import time
import traceback

import styling_constants as sc
import ui
from config import (
    get_diff_playlist_path,
    get_directory_path,
    get_first_playlist_path,
    get_merged_playlist_path,
    get_new_path,
    get_not_found_path,
    get_second_playlist_path,
    get_xspf_diff_path,
    update_paths_from_config,
)
from config_manager import config_manager
from playlist_analyzer import (
    analyze_playlist,
    checkin_xspf_diff,
    create_new_file_with_diff,
    merge_playlists,
    replace_path_simple,
    replace_path_smart,
)


def get_cli_playlist_paths(args: list[str] | None = None) -> list[str]:
    """Возвращает до двух абсолютных путей к плейлистам из позиционных аргументов CLI."""
    arguments = sys.argv[1:] if args is None else args
    paths = []
    for arg in arguments:
        if arg and not arg.startswith('-'):
            paths.append(os.path.abspath(os.path.expanduser(arg)))
            if len(paths) == 2:
                break
    return paths


def apply_cli_playlists(playlist_paths: list[str]) -> None:
    """Подставляет плейлисты из аргументов как первый и второй на текущий сеанс."""
    if not playlist_paths:
        return
    config_manager.set_path(sc.SECTION_PATHS, sc.PARAM_FIRST_PLAYLIST,
                            playlist_paths[0], make_relative=False)
    if len(playlist_paths) > 1:
        config_manager.set_path(sc.SECTION_PATHS, sc.PARAM_SECOND_PLAYLIST,
                                playlist_paths[1], make_relative=False)


def main(args: list[str] | None = None) -> None:
    """Основная функция программы."""
    cli_playlists = get_cli_playlist_paths(args)
    for playlist_path in cli_playlists:
        if not os.path.isfile(playlist_path):
            ui.show_message(f"Файл плейлиста не найден: {playlist_path}", "error")
            return

    # Создаем дефолтный config.ini если его нет
    if not os.path.exists(config_manager.config_path):
        if cli_playlists:
            # Запуск с плейлистами в аргументах не требует ручной настройки конфига
            config_manager.init_default_config_in_memory()
            apply_cli_playlists(cli_playlists)
            config_manager.create_directories()
        else:
            ui.print_header()
            ui.show_message("Конфигурационный файл не найден!", "warning")
            ui.print_simple("Создаю файл с настройками по умолчанию...")

            try:
                config_manager.create_default_config()
                config_manager.load_config()
                update_paths_from_config()
                ui.show_message("Конфигурационный файл создан успешно!", "success")
                ui.print_simple("\nИспользуйте пункт 0 в меню для редактирования настроек")
                ui.print_simple("Все пути автоматически преобразуются в абсолютные относительно программы")
            except Exception as ex:
                ui.show_message(f"Ошибка при создании конфигурации: {ex}", "error")

            ui.input_with_prompt(ui.color_text("\nНажмите Enter для продолжения... ", sc.Color.DIM))
    elif cli_playlists:
        apply_cli_playlists(cli_playlists)

    while True:
        try:
            ui.display_menu()
            choice = ui.get_user_choice()

            if choice == 0:
                # Редактирование конфигурации
                ui.show_operation_header("Редактирование конфигурации",
                                         "Изменение настроек программы")
                config_was_updated = config_manager.edit_config_interactively()

                # Обновляем пути после редактирования
                if config_was_updated:
                    if update_paths_from_config():
                        ui.show_message("Настройки успешно обновлены!", "success")
                    else:
                        ui.show_message("Не удалось обновить настройки!", "error")

            elif choice == 1:
                ui.show_operation_header("Анализ сломанных ссылок",
                                         "Проверка работоспособности путей в плейлисте")
                if os.path.exists(get_first_playlist_path()):
                    analyze_playlist(get_first_playlist_path())
                else:
                    ui.show_message(f"Файл не найден: {get_first_playlist_path()}", "error")
                    ui.show_message("Используйте пункт 0 для настройки правильного пути", "warning")

            elif choice == 2:
                ui.show_operation_header("Простая замена путей",
                                         "Замена базового пути для всех файлов")
                if os.path.exists(get_first_playlist_path()):
                    ui.print_simple(f"\nИспользуется путь для замены: {get_new_path()}")
                    replace_path_simple(get_first_playlist_path(), get_new_path())
                else:
                    ui.show_message(f"Файл плейлиста не найден: {get_first_playlist_path()}",
                                    "error")

            elif choice == 3:
                ui.show_operation_header("Умная замена путей",
                                         "Поиск файлов по имени в директориях")
                if os.path.exists(get_first_playlist_path()):
                    if os.path.exists(get_directory_path()):
                        replace_path_smart(get_first_playlist_path(), get_directory_path(),
                                           get_not_found_path())
                    else:
                        ui.show_message(f"Директория для поиска не найдена: {get_directory_path()}",
                                        "error")
                        ui.show_message("Используйте пункт 0 для настройки правильного пути",
                                        "warning")
                else:
                    ui.show_message(f"Файл плейлиста не найден: {get_first_playlist_path()}",
                                    "error")

            elif choice == 4:
                ui.show_operation_header("Сравнение плейлистов",
                                         "Поиск различий между двумя XSPF файлами")
                if os.path.exists(get_first_playlist_path()) and os.path.exists(get_second_playlist_path()):
                    checkin_xspf_diff(get_first_playlist_path(), get_second_playlist_path(),
                                      get_xspf_diff_path())
                else:
                    ui.show_message("Один или оба файла плейлистов не найдены:", "error")
                    if not os.path.exists(get_first_playlist_path()):
                        ui.print_simple(f"  • {get_first_playlist_path()}")
                    if not os.path.exists(get_second_playlist_path()):
                        ui.print_simple(f"  • {get_second_playlist_path()}")

            elif choice == 5:
                ui.show_operation_header("Создание плейлиста из различий",
                                         "Создание нового XSPF файла на основе различий")
                create_new_file_with_diff(get_xspf_diff_path(), get_diff_playlist_path())

            elif choice == 6:
                ui.show_operation_header("Объединение плейлистов",
                                         "Создание нового XSPF файла с уникальными треками")
                first_playlist_path = get_first_playlist_path()
                second_playlist_path = get_second_playlist_path()
                output_playlist_path = get_merged_playlist_path()  # <-- Используем новый путь

                if os.path.exists(first_playlist_path) and os.path.exists(second_playlist_path):
                    merge_playlists(first_playlist_path, second_playlist_path, output_playlist_path)
                else:
                    ui.show_message("Один или оба файла плейлистов не найдены.", "error")
                    if not os.path.exists(first_playlist_path):
                        ui.print_simple(f"  • {first_playlist_path}")
                    if not os.path.exists(second_playlist_path):
                        ui.print_simple(f"  • {second_playlist_path}")

            elif choice == 7:
                ui.show_operation_header("Обновление настроек",
                                         "Перезагрузка конфигурации из файла")
                if update_paths_from_config():
                    ui.show_message("Настройки успешно обновлены!", "success")
                else:
                    ui.show_message("Не удалось обновить настройки!", "error")
                    ui.show_message("Используйте пункт 0 для редактирования конфигурации.", "warning")
                    ui.show_message("Или проверьте наличие файла config.ini в директории программы.",
                                    "warning")

            elif choice == 8:
                ui.show_operation_header("Просмотр настроек",
                                         "Отображение всех текущих параметров программы")
                ui.show_current_settings()

            elif choice == 9:
                ui.show_operation_header("Завершение работы", "Выход из программы")
                ui.goodbye_msg(sc.GOODBYE_MESSAGE)

                ui.print_empty_line()
                ui.print_simple(ui.color_text(f"Программа завершится через {sc.EXIT_COUNTDOWN_SECONDS} секунды...",
                                              sc.Color.YELLOW))
                for i in range(sc.EXIT_COUNTDOWN_SECONDS, 0, -1):
                    ui.print_simple(ui.color_text(f"  {i}...", sc.Color.YELLOW))
                    time.sleep(1)

                sys.exit(0)

            # Добавляем паузу между операциями
            if choice != 8:  # Не добавляем паузу после показа настроек
                ui.print_empty_line()
                ui.input_with_prompt(ui.color_text("Нажмите Enter для возврата в меню... ", sc.Color.DIM))

        except KeyboardInterrupt:
            ui.print_empty_line()
            ui.print_simple(ui.color_text("Программа прервана пользователем.", sc.Color.YELLOW))
            sys.exit(0)
        except Exception as ex:
            ui.show_message(f"Произошла ошибка: {ex}", "error")
            traceback.print_exc()

            ui.print_empty_line()
            ui.input_with_prompt(ui.color_text("Нажмите Enter для продолжения... ", sc.Color.DIM))


if __name__ == "__main__":
    # Гарантируем UTF-8 для stdout/stderr (важно для exe и перенаправленного вывода в Windows)
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, 'reconfigure'):
            try:
                _stream.reconfigure(encoding='utf-8', errors='replace')
            except (OSError, ValueError):
                pass

    # Проверяем, поддерживает ли терминал цвета
    try:
        # Для Windows
        if os.name == 'nt':
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except (OSError, AttributeError):
        pass

    # Запускаем программу
    try:
        main()
    except KeyboardInterrupt:
        ui.print_empty_line()
        ui.print_simple(ui.color_text("Программа прервана пользователем.", sc.Color.YELLOW))
        sys.exit(0)
    except Exception as e:
        ui.print_empty_line()
        ui.print_simple(ui.color_text(f"\nКритическая ошибка: {e}", sc.Color.RED + sc.Color.BOLD))
        traceback.print_exc()
        sys.exit(1)
