"""
Главный файл для запуска программы работы с XSPF плейлистами.
Поддерживает интерактивное меню и неинтерактивный CLI (argparse).
"""

import argparse
import contextlib
import ctypes
import os
import sys
import time
import traceback
from typing import Iterator

import console
import i18n
import playlist_analyzer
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


CLI_COMMANDS = (
    "analyze",
    "replace-simple",
    "replace-smart",
    "diff",
    "from-diff",
    "merge",
)


class LocalizedArgumentParser(argparse.ArgumentParser):
    """ArgumentParser с локализованным сообщением об ошибке аргументов."""

    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        error_text = i18n.t("cli.error.argument", error=message)
        self.exit(2, console.colorize(f"[X] {error_text}", console.Style.ERROR) + "\n")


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


def _scan_option(args: list[str], option: str) -> str | None:
    """Достаёт значение опции из сырого списка аргументов (для ранней настройки)."""
    for i, arg in enumerate(args):
        if arg == option and i + 1 < len(args):
            return args[i + 1]
        if arg.startswith(option + "="):
            return arg.split("=", 1)[1]
    return None


def _has_flag(args: list[str], flag: str) -> bool:
    return flag in args


def _detect_subcommand(args: list[str]) -> str | None:
    """Определяет, начинается ли вызов с известной подкоманды."""
    skip_next = False
    for arg in args:
        if skip_next:
            skip_next = False
            continue
        if arg == "--lang":
            skip_next = True
            continue
        if arg.startswith("-"):
            continue
        return arg if arg in CLI_COMMANDS else None
    return None


def _add_subcommand_global_options(subparser: argparse.ArgumentParser) -> None:
    """Позволяет указывать --lang и --no-color также после имени подкоманды."""
    subparser.add_argument(
        "--lang",
        choices=("en", "ru"),
        default=argparse.SUPPRESS,
        help=i18n.t("cli.arg.lang"),
    )
    subparser.add_argument(
        "--no-color",
        action="store_true",
        default=argparse.SUPPRESS,
        help=i18n.t("cli.arg.no_color"),
    )


def _build_parser(is_command_mode: bool) -> argparse.ArgumentParser:
    description = i18n.t("cli.description")
    epilog = i18n.t("cli.usage.epilog")

    parser = LocalizedArgumentParser(
        prog="main.py",
        description=description,
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--lang",
        choices=("en", "ru"),
        default=None,
        help=i18n.t("cli.arg.lang"),
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help=i18n.t("cli.arg.no_color"),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=i18n.t("cli.version_line", version=sc.APP_VERSION),
        help=i18n.t("cli.arg.version"),
    )

    if not is_command_mode:
        parser.add_argument(
            "playlists",
            nargs="*",
            help=i18n.t("cli.arg.playlists"),
        )
        return parser

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_analyze = subparsers.add_parser(
        "analyze", help=i18n.t("cli.command.analyze.help"),
        description=i18n.t("cli.command.analyze.help"),
    )
    p_analyze.add_argument("playlist", help=i18n.t("cli.arg.playlist"))
    p_analyze.add_argument("--report", default=None, help=i18n.t("cli.arg.report"))

    p_simple = subparsers.add_parser(
        "replace-simple", help=i18n.t("cli.command.replace_simple.help"),
        description=i18n.t("cli.command.replace_simple.help"),
    )
    p_simple.add_argument("playlist", help=i18n.t("cli.arg.playlist"))
    p_simple.add_argument("new_dir", help=i18n.t("cli.arg.new_dir"))
    p_simple.add_argument("--output-dir", default=None,
                          help=i18n.t("cli.arg.output_dir"))

    p_smart = subparsers.add_parser(
        "replace-smart", help=i18n.t("cli.command.replace_smart.help"),
        description=i18n.t("cli.command.replace_smart.help"),
    )
    p_smart.add_argument("playlist", help=i18n.t("cli.arg.playlist"))
    p_smart.add_argument("music_dir", help=i18n.t("cli.arg.music_dir"))
    p_smart.add_argument("--not-found", default=None,
                         help=i18n.t("cli.arg.not_found"))
    p_smart.add_argument("--output-dir", default=None,
                         help=i18n.t("cli.arg.output_dir"))

    p_diff = subparsers.add_parser(
        "diff", help=i18n.t("cli.command.diff.help"),
        description=i18n.t("cli.command.diff.help"),
    )
    p_diff.add_argument("playlist1", help=i18n.t("cli.arg.playlist1"))
    p_diff.add_argument("playlist2", help=i18n.t("cli.arg.playlist2"))
    p_diff.add_argument("--report", default=None, help=i18n.t("cli.arg.report"))

    p_from_diff = subparsers.add_parser(
        "from-diff", help=i18n.t("cli.command.from_diff.help"),
        description=i18n.t("cli.command.from_diff.help"),
    )
    p_from_diff.add_argument("--diff-file", default=None,
                             help=i18n.t("cli.arg.diff_file"))
    p_from_diff.add_argument("--output", default=None, help=i18n.t("cli.arg.output"))

    p_merge = subparsers.add_parser(
        "merge", help=i18n.t("cli.command.merge.help"),
        description=i18n.t("cli.command.merge.help"),
    )
    p_merge.add_argument("playlist1", help=i18n.t("cli.arg.playlist1"))
    p_merge.add_argument("playlist2", help=i18n.t("cli.arg.playlist2"))
    p_merge.add_argument("--output", default=None, help=i18n.t("cli.arg.output"))

    for subparser in (p_analyze, p_simple, p_smart, p_diff, p_from_diff, p_merge):
        _add_subcommand_global_options(subparser)

    return parser


@contextlib.contextmanager
def _override_attr(module, name: str, value) -> Iterator[None]:
    """Временно подменяет атрибут модуля (для CLI-опций вывода)."""
    original = getattr(module, name)
    setattr(module, name, value)
    try:
        yield
    finally:
        setattr(module, name, original)


def _absolute_arg(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))


def _validate_file(path: str) -> bool:
    if not os.path.isfile(path):
        console.print_error(
            i18n.t("cli.error.file_not_found", path=path),
            file=sys.stderr,
        )
        return False
    return True


def _validate_dir(path: str) -> bool:
    if not os.path.isdir(path):
        console.print_error(
            i18n.t("cli.error.dir_not_found", path=path),
            file=sys.stderr,
        )
        return False
    return True


def _run_cli_command(args: argparse.Namespace) -> int:
    """Выполняет CLI-подкоманду и возвращает код возврата 0/1."""
    try:
        if args.command == "analyze":
            playlist = _absolute_arg(args.playlist)
            if not _validate_file(playlist):
                return 2
            if args.report:
                report = _absolute_arg(args.report)
                with _override_attr(playlist_analyzer, "get_saved_file_path",
                                    lambda: report):
                    analyze_playlist(playlist)
            else:
                analyze_playlist(playlist)
            return 0

        if args.command == "replace-simple":
            playlist = _absolute_arg(args.playlist)
            if not _validate_file(playlist):
                return 2
            new_dir = _absolute_arg(args.new_dir)
            if args.output_dir:
                output_dir = _absolute_arg(args.output_dir)
                with _override_attr(playlist_analyzer, "get_playlists_edited_dir",
                                    lambda: output_dir):
                    replace_path_simple(playlist, new_dir)
            else:
                replace_path_simple(playlist, new_dir)
            return 0

        if args.command == "replace-smart":
            playlist = _absolute_arg(args.playlist)
            music_dir = _absolute_arg(args.music_dir)
            if not _validate_file(playlist) or not _validate_dir(music_dir):
                return 2
            not_found = _absolute_arg(args.not_found) if args.not_found else get_not_found_path()
            if args.output_dir:
                output_dir = _absolute_arg(args.output_dir)
                with _override_attr(playlist_analyzer, "get_playlists_edited_dir",
                                    lambda: output_dir):
                    replace_path_smart(playlist, music_dir, not_found)
            else:
                replace_path_smart(playlist, music_dir, not_found)
            return 0

        if args.command == "diff":
            playlist1 = _absolute_arg(args.playlist1)
            playlist2 = _absolute_arg(args.playlist2)
            if not _validate_file(playlist1) or not _validate_file(playlist2):
                return 2
            report = _absolute_arg(args.report) if args.report else get_xspf_diff_path()
            checkin_xspf_diff(playlist1, playlist2, report)
            return 0

        if args.command == "from-diff":
            diff_file = (_absolute_arg(args.diff_file) if args.diff_file
                         else get_xspf_diff_path())
            if not _validate_file(diff_file):
                return 1
            output = _absolute_arg(args.output) if args.output else get_diff_playlist_path()
            if playlist_analyzer._find_latest_diff_manifest(diff_file) is None:
                console.print_error(
                    i18n.t("analyzer.from_diff.manifest_not_found",
                           path=playlist_analyzer.get_diff_manifest_path(diff_file)),
                    file=sys.stderr,
                )
                return 1
            create_new_file_with_diff(diff_file, output)
            return 0

        if args.command == "merge":
            playlist1 = _absolute_arg(args.playlist1)
            playlist2 = _absolute_arg(args.playlist2)
            if not _validate_file(playlist1) or not _validate_file(playlist2):
                return 2
            output = (_absolute_arg(args.output) if args.output
                      else get_merged_playlist_path())
            merge_playlists(playlist1, playlist2, output)
            return 0

    except Exception as exc:
        console.print_error(
            i18n.t("cli.error.operation_failed", operation=exc),
            file=sys.stderr,
        )
        return 1

    return 2


def _run_interactive(playlist_paths: list[str]) -> None:
    """Запускает интерактивное меню."""
    for playlist_path in playlist_paths:
        if not os.path.isfile(playlist_path):
            ui.show_message(
                i18n.t("main.playlist_file_not_found", path=playlist_path),
                "error",
            )
            return

    # Создаем дефолтный config.ini если его нет
    if not os.path.exists(config_manager.config_path):
        if playlist_paths:
            # Запуск с плейлистами в аргументах не требует ручной настройки конфига
            config_manager.init_default_config_in_memory()
            apply_cli_playlists(playlist_paths)
            config_manager.create_directories()
        else:
            ui.print_header()
            ui.show_message(i18n.t("main.config_not_found"), "warning")
            ui.show_message(i18n.t("main.creating_config"), "info")

            try:
                config_manager.create_default_config()
                config_manager.load_config()
                i18n.set_language(config_manager.get_language())
                update_paths_from_config()
                ui.show_message(i18n.t("main.config_created"), "success")
                ui.show_message(i18n.t("main.use_item_zero_settings"), "info")
                ui.show_message(i18n.t("main.paths_converted_absolute"), "info")
            except Exception as ex:
                ui.show_message(
                    i18n.t("main.config_create_error", error=ex),
                    "error",
                )

            ui.input_with_prompt(ui.color_text(
                "\n" + i18n.t("common.press_enter"), sc.Color.DIM,
            ))
    elif playlist_paths:
        apply_cli_playlists(playlist_paths)

    config_manager.create_directories()

    while True:
        try:
            ui.display_menu()
            choice = ui.get_user_choice()

            if choice == 0:
                # Редактирование конфигурации
                ui.show_operation_header(
                    i18n.t("main.op.edit_config.name"),
                    i18n.t("main.op.edit_config.desc"),
                )
                config_was_updated = config_manager.edit_config_interactively()

                # Обновляем пути после редактирования
                if config_was_updated:
                    if update_paths_from_config():
                        ui.show_message(i18n.t("main.settings_updated"), "success")
                    else:
                        ui.show_message(i18n.t("main.settings_update_failed"), "error")

            elif choice == 1:
                ui.show_operation_header(
                    i18n.t("main.op.analyze.name"),
                    i18n.t("main.op.analyze.desc"),
                )
                if os.path.exists(get_first_playlist_path()):
                    analyze_playlist(get_first_playlist_path())
                else:
                    ui.show_message(
                        i18n.t("main.file_not_found", path=get_first_playlist_path()),
                        "error",
                    )
                    ui.show_message(i18n.t("ui.use_item_zero"), "warning")

            elif choice == 2:
                ui.show_operation_header(
                    i18n.t("main.op.simple.name"),
                    i18n.t("main.op.simple.desc"),
                )
                if os.path.exists(get_first_playlist_path()):
                    ui.show_message(
                        i18n.t("main.using_replacement_path", path=get_new_path()),
                        "info",
                    )
                    replace_path_simple(get_first_playlist_path(), get_new_path())
                else:
                    ui.show_message(
                        i18n.t("main.playlist_file_not_found",
                               path=get_first_playlist_path()),
                        "error",
                    )

            elif choice == 3:
                ui.show_operation_header(
                    i18n.t("main.op.smart.name"),
                    i18n.t("main.op.smart.desc"),
                )
                if os.path.exists(get_first_playlist_path()):
                    if os.path.exists(get_directory_path()):
                        replace_path_smart(get_first_playlist_path(), get_directory_path(),
                                           get_not_found_path())
                    else:
                        ui.show_message(
                            i18n.t("main.search_dir_not_found",
                                   path=get_directory_path()),
                            "error",
                        )
                        ui.show_message(i18n.t("ui.use_item_zero"), "warning")
                else:
                    ui.show_message(
                        i18n.t("main.playlist_file_not_found",
                               path=get_first_playlist_path()),
                        "error",
                    )

            elif choice == 4:
                ui.show_operation_header(
                    i18n.t("main.op.diff.name"),
                    i18n.t("main.op.diff.desc"),
                )
                if os.path.exists(get_first_playlist_path()) and os.path.exists(get_second_playlist_path()):
                    checkin_xspf_diff(get_first_playlist_path(), get_second_playlist_path(),
                                      get_xspf_diff_path())
                else:
                    ui.show_message(i18n.t("main.one_or_both_not_found_colon"), "error")
                    if not os.path.exists(get_first_playlist_path()):
                        print(console.colorize(f"  - {get_first_playlist_path()}",
                                               console.Style.ERROR))
                    if not os.path.exists(get_second_playlist_path()):
                        print(console.colorize(f"  - {get_second_playlist_path()}",
                                               console.Style.ERROR))

            elif choice == 5:
                ui.show_operation_header(
                    i18n.t("main.op.from_diff.name"),
                    i18n.t("main.op.from_diff.desc"),
                )
                create_new_file_with_diff(get_xspf_diff_path(), get_diff_playlist_path())

            elif choice == 6:
                ui.show_operation_header(
                    i18n.t("main.op.merge.name"),
                    i18n.t("main.op.merge.desc"),
                )
                first_playlist_path = get_first_playlist_path()
                second_playlist_path = get_second_playlist_path()
                output_playlist_path = get_merged_playlist_path()

                if os.path.exists(first_playlist_path) and os.path.exists(second_playlist_path):
                    merge_playlists(first_playlist_path, second_playlist_path,
                                    output_playlist_path)
                else:
                    ui.show_message(i18n.t("main.one_or_both_not_found"), "error")
                    if not os.path.exists(first_playlist_path):
                        print(console.colorize(f"  - {first_playlist_path}",
                                               console.Style.ERROR))
                    if not os.path.exists(second_playlist_path):
                        print(console.colorize(f"  - {second_playlist_path}",
                                               console.Style.ERROR))

            elif choice == 7:
                ui.show_operation_header(
                    i18n.t("main.op.reload.name"),
                    i18n.t("main.op.reload.desc"),
                )
                if update_paths_from_config():
                    i18n.set_language(config_manager.get_language())
                    ui.show_message(i18n.t("main.settings_updated"), "success")
                else:
                    ui.show_message(i18n.t("main.settings_update_failed"), "error")
                    ui.show_message(i18n.t("main.use_item_zero_settings"), "warning")
                    ui.show_message(i18n.t("main.or_check_config"), "warning")

            elif choice == 8:
                ui.show_operation_header(
                    i18n.t("main.op.view.name"),
                    i18n.t("main.op.view.desc"),
                )
                ui.show_current_settings()

            elif choice == 9:
                ui.show_operation_header(
                    i18n.t("main.op.exit.name"),
                    i18n.t("main.op.exit.desc"),
                )
                ui.goodbye_msg(i18n.t("goodbye.message"))

                ui.print_empty_line()
                ui.print_simple(ui.color_text(
                    i18n.t("main.exit_countdown", seconds=sc.EXIT_COUNTDOWN_SECONDS),
                    sc.Color.YELLOW,
                ))
                for i in range(sc.EXIT_COUNTDOWN_SECONDS, 0, -1):
                    ui.print_simple(ui.color_text(f"  {i}...", sc.Color.YELLOW))
                    time.sleep(1)

                sys.exit(0)

            # Добавляем паузу между операциями
            if choice != 8:  # Не добавляем паузу после показа настроек
                ui.print_empty_line()
                ui.input_with_prompt(ui.color_text(
                    i18n.t("common.press_enter_return"), sc.Color.DIM,
                ))

        except KeyboardInterrupt:
            ui.print_empty_line()
            console.print_info(i18n.t("main.interrupted"))
            sys.exit(0)
        except Exception as ex:
            ui.show_message(i18n.t("main.error_occurred", error=ex), "error")
            traceback.print_exc()

            ui.print_empty_line()
            ui.input_with_prompt(ui.color_text(
                i18n.t("common.press_enter"), sc.Color.DIM,
            ))


def main(args: list[str] | None = None) -> int | None:
    """Основная функция программы."""
    arguments = list(sys.argv[1:] if args is None else args)

    # Ранняя настройка языка и цветов до построения парсера (для --help/--version)
    early_lang = _scan_option(arguments, "--lang")
    if early_lang:
        i18n.set_language(early_lang)
    else:
        i18n.set_language(config_manager.get_language())

    if _has_flag(arguments, "--no-color"):
        console.set_color_enabled(False)

    has_help_flag = "-h" in arguments or "--help" in arguments
    is_command_mode = _detect_subcommand(arguments) is not None or has_help_flag
    parser = _build_parser(is_command_mode)
    parsed = parser.parse_args(arguments)

    if parsed.no_color:
        console.set_color_enabled(False)
    if parsed.lang:
        i18n.set_language(parsed.lang)

    if is_command_mode:
        return _run_cli_command(parsed)

    playlist_paths = [os.path.abspath(os.path.expanduser(p))
                      for p in parsed.playlists[:2]]
    _run_interactive(playlist_paths)
    return None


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
        exit_code = main()
        if isinstance(exit_code, int):
            sys.exit(exit_code)
    except KeyboardInterrupt:
        ui.print_empty_line()
        console.print_info(i18n.t("main.interrupted"))
        sys.exit(0)
    except Exception as e:
        ui.print_empty_line()
        ui.print_simple(ui.color_text(
            i18n.t("main.critical_error", error=e),
            sc.Color.RED + sc.Color.BOLD,
        ))
        traceback.print_exc()
        sys.exit(1)
