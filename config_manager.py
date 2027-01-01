"""
Менеджер конфигурации для работы с config.ini файлом.
"""

import configparser
import os
import sys
from typing import Any, Dict, Optional

import console
import i18n


def _is_path_option(section: str, key: str) -> bool:
    """Является ли параметр путём (все параметры PATHS/DIRECTORIES/FILES — пути)."""
    return section in ('PATHS', 'DIRECTORIES', 'FILES')


def get_exe_dir() -> str:
    """Получает директорию, где находится исполняемый файл или скрипт."""
    if getattr(sys, 'frozen', False):
        # Если программа собрана в exe (PyInstaller)
        return os.path.dirname(sys.executable)
    else:
        # Если запущена как Python скрипт
        return os.path.dirname(os.path.abspath(__file__))


class ConfigManager:
    """Класс для управления конфигурацией программы."""

    # Определяем ширину заголовка как константу класса или атрибут экземпляра (чаще константа)
    CONFIG_CREATION_HEADER_WIDTH_60 = 60

    def __init__(self, config_path: Optional[str] = None):
        # Определяем директорию exe файла
        self.exe_dir = get_exe_dir()

        # Путь к конфиг файлу (рядом с exe)
        if config_path is None:
            self.config_path = os.path.join(self.exe_dir, "config.ini")
        else:
            # Если путь относительный, делаем абсолютным относительно exe
            if not os.path.isabs(config_path):
                self.config_path = os.path.join(self.exe_dir, config_path)
            else:
                self.config_path = config_path

        self.config = configparser.ConfigParser()
        self.default_config = self.get_default_config()

    def get_default_config(self) -> Dict[str, Dict[str, Any]]:
        """Возвращает конфигурацию по умолчанию."""
        exe_dir = self.exe_dir

        return {
            'PATHS': {
                'first_playlist': os.path.join(exe_dir, 'playlists', 'playlist.xspf'),
                'second_playlist': os.path.join(exe_dir, 'playlists', 'playlist2.xspf'),
                'diff_playlist': os.path.join(exe_dir, 'playlists', 'diff_playlist.xspf'),
                'new_path': 'C:/path/to/your/files',
                'directory_path': 'C:/path/to/search/in',
            },
            'DIRECTORIES': {
                'playlists': os.path.join(exe_dir, 'playlists'),
                'playlists_edited': os.path.join(exe_dir, 'playlists_edited'),
                'broken_links': os.path.join(exe_dir, 'broken_links'),
            },
            'FILES': {
                'saved_file': os.path.join(exe_dir, 'broken_links', 'broken_links.txt'),
                'xspf_diff': os.path.join(exe_dir, 'broken_links', 'xspf_diff.txt'),
                'not_found': os.path.join(exe_dir, 'broken_links', 'files_not_found.txt'),
                'merged_playlist': os.path.join(exe_dir, 'playlists_edited', 'merged_playlist.xspf'),
            },
            'SETTINGS': {
                'language': i18n.DEFAULT_LANGUAGE,
                'auto_create_dirs': 'yes',
                'use_relative_paths': 'no',
                'show_debug_info': 'no',
            }
        }

    def normalize_path(self, path: str) -> str:
        """Нормализует путь: делает абсолютным относительно exe директории."""
        if not path or not isinstance(path, str):
            return path or ''

        # Убираем лишние пробелы
        path = path.strip()

        # Если путь содержит переменные окружения Windows (%VAR%)
        if '%' in path:
            # Пытаемся расширить переменные окружения
            try:
                expanded = os.path.expandvars(path)
                if expanded != path:  # Если переменные были расширены
                    if os.path.isabs(expanded):
                        return os.path.normpath(expanded).replace('\\', '/')
            except (TypeError, OSError):
                pass

        # Если путь уже абсолютный, нормализуем и возвращаем
        if os.path.isabs(path):
            return os.path.normpath(path).replace('\\', '/')

        # Делаем путь абсолютным относительно директории exe
        abs_path = os.path.join(self.exe_dir, path)
        return os.path.normpath(abs_path).replace('\\', '/')

    def denormalize_path(self, path: str) -> str:
        """Преобразует абсолютный путь в относительный (если он внутри exe директории)."""
        if not path:
            return ''

        try:
            # Пытаемся сделать путь относительным
            rel_path = os.path.relpath(path, self.exe_dir)

            # Проверяем, не выходит ли путь за пределы директории exe
            if not rel_path.startswith('..'):
                # Если путь ведет в текущую директорию ('.'), возвращаем пустую строку
                if rel_path == '.':
                    return ''
                return rel_path.replace('\\', '/')

            # Если путь выходит за пределы директории exe, возвращаем как есть
            return path.replace('\\', '/')

        except ValueError:
            # Может возникнуть на Windows при разных дисках
            return path.replace('\\', '/')

    def is_relative_display_enabled(self) -> bool:
        """Включён ли относительный режим отображения путей."""
        try:
            return self.config.getboolean('SETTINGS', 'use_relative_paths', fallback=False)
        except ValueError:
            return False

    def format_display_path(self, path: str) -> str:
        """Форматирует путь только для показа в консоли с учётом режима отображения."""
        if not path:
            return ''
        normalized = self.normalize_path(path)
        if self.is_relative_display_enabled():
            return self.denormalize_path(normalized)
        return normalized

    def get_path(self, section: str, option: str) -> str:
        """Получает путь из конфигурации и всегда возвращает нормализованный абсолютный путь."""
        try:
            raw_value = self.config.get(section, option)

            # Для SETTINGS значения не являются путями
            if section == 'SETTINGS':
                return raw_value

            return self.normalize_path(raw_value)

        except (configparser.NoSectionError, configparser.NoOptionError):
            # Если параметр не найден, берем значение по умолчанию
            default_value = self.default_config.get(section, {}).get(option, '')
            if section == 'SETTINGS':
                return str(default_value)
            return self.normalize_path(str(default_value))

    def get_display_path(self, section: str, option: str) -> str:
        """Возвращает путь только для отображения с учётом use_relative_paths."""
        if section == 'SETTINGS':
            return self.get_path(section, option)
        path = self.get_path(section, option)
        if self.is_relative_display_enabled():
            return self.denormalize_path(path)
        return path

    def get_language(self) -> str:
        """Возвращает язык интерфейса из конфигурации (по умолчанию en)."""
        try:
            raw = self.config.get('SETTINGS', 'language', fallback='')
        except (configparser.NoSectionError, configparser.NoOptionError):
            raw = ''
        return i18n.normalize_language(raw)

    def set_path(self, section: str, option: str, value: str, make_relative: bool = None) -> None:
        """Устанавливает значение в конфигурации."""
        if section not in self.config:
            self.config[section] = {}

        # Определяем, нужно ли сохранять как относительный путь
        if make_relative is None:
            make_relative = self.is_relative_display_enabled()

        # Преобразуем значение для сохранения
        if make_relative and section != 'SETTINGS':
            value_to_save = self.denormalize_path(self.normalize_path(value))
        else:
            value_to_save = value.replace('\\', '/')

        # Сохраняем
        self.config[section][option] = value_to_save

    def init_default_config_in_memory(self) -> None:
        """Заполняет конфигурацию значениями по умолчанию без записи файла на диск."""
        self.config = configparser.ConfigParser()
        for section, options in self.default_config.items():
            self.config[section] = {}
            for key, value in options.items():
                if _is_path_option(section, key):
                    self.config[section][key] = self.denormalize_path(str(value))
                else:
                    self.config[section][key] = str(value)

    def create_default_config(self) -> None:
        """Создает конфигурационный файл с настройками по умолчанию."""
        header_width = self.CONFIG_CREATION_HEADER_WIDTH_60
        console.print_section(i18n.t("config.creating.title"), width=header_width)

        print(i18n.t("common.program_directory", path=self.exe_dir))
        print(i18n.t("config.file_will_be_created", path=self.config_path))

        # Создаем конфиг с значениями по умолчанию
        for section, options in self.default_config.items():
            self.config[section] = {}
            for key, value in options.items():
                # Для путей сохраняем как относительные (для читаемости)
                if _is_path_option(section, key):
                    rel_value = self.denormalize_path(str(value))
                    self.config[section][key] = rel_value
                else:
                    self.config[section][key] = str(value)

        # Сохраняем конфиг файл
        try:
            with open(self.config_path, 'w', encoding='utf-8') as configfile:
                self.config.write(configfile)

            console.print_success(i18n.t("config.created_success"))
            print(i18n.t("config.path_label", path=self.config_path))

            # Показываем справку по путям
            self.show_path_help()

        except Exception as e:
            console.print_error(i18n.t("config.create_error", error=e))
            console.print_note(i18n.t("config.write_permission_dir", path=self.exe_dir))

    def show_path_help(self) -> None:
        """Показывает справку по формату путей."""
        header_width = self.CONFIG_CREATION_HEADER_WIDTH_60
        console.print_section(i18n.t("config.help.title"), width=header_width)

        def _subheading(text: str) -> None:
            print("\n" + console.colorize(text, console.Style.HEADER))

        print(i18n.t("config.help.formats"))
        _subheading(i18n.t("config.help.absolute_title"))
        print(i18n.t("config.help.absolute_win1"))
        print(i18n.t("config.help.absolute_win2"))
        print(i18n.t("config.help.absolute_posix"))

        _subheading(i18n.t("config.help.relative_title"))
        print(i18n.t("config.help.relative_1"))
        print(i18n.t("config.help.relative_2"))
        print(i18n.t("config.help.relative_3"))

        _subheading(i18n.t("config.help.env_title"))
        print(i18n.t("config.help.env_1"))
        print(i18n.t("config.help.env_2"))

        _subheading(i18n.t("config.help.network_title"))
        print(i18n.t("config.help.network_1"))
        print(i18n.t("config.help.network_2"))

        print()
        console.print_info(i18n.t("config.help.advice"))
        console.print_note(i18n.t("common.edit_config_tip"))

        console.print_prompt("\n" + i18n.t("common.press_enter"))
        print()

    def load_config(self) -> bool:
        """Загружает конфигурацию из файла."""
        # Проверяем существование файла
        if not os.path.exists(self.config_path):
            console.print_warning(i18n.t("config.load_not_found", path=self.config_path))
            return False

        try:
            # ВАЖНО: СОЗДАЕМ НОВЫЙ ПУСТОЙ КОНФИГ ПЕРЕД ЧТЕНИЕМ
            self.config = configparser.ConfigParser()

            # Читаем конфиг файл
            self.config.read(self.config_path, encoding='utf-8')

            # Проверяем наличие обязательных секций
            required_sections = ['PATHS', 'DIRECTORIES', 'FILES', 'SETTINGS']
            for section in required_sections:
                if section not in self.config:
                    console.print_warning(i18n.t("config.missing_section", section=section))
                    # Добавляем недостающие секции со значениями по умолчанию
                    if section in self.default_config:
                        self.config[section] = {
                            key: str(value) for key, value in self.default_config[section].items()
                        }

            # Показываем информацию о загрузке (если включена отладка)
            try:
                if self.config.getboolean('SETTINGS', 'show_debug_info', fallback=False):
                    console.print_success(i18n.t("config.loaded_from", path=self.config_path))
                    print("   " + i18n.t("common.program_directory", path=self.exe_dir))
            except ValueError:
                pass

            return True

        except configparser.Error as e:
            console.print_error(i18n.t("config.read_error", error=e))
            console.print_note(i18n.t("config.check_syntax"))
            return False
        except Exception as e:
            console.print_error(i18n.t("config.unexpected_load_error", error=e))
            return False

    def save_config(self) -> bool:
        """Сохраняет текущую конфигурацию в файл."""
        try:
            # Создаем директорию для конфиг файла, если её нет
            config_dir = os.path.dirname(self.config_path)
            if config_dir and not os.path.exists(config_dir):
                os.makedirs(config_dir, exist_ok=True)

            # Сохраняем конфиг файл
            with open(self.config_path, 'w', encoding='utf-8') as configfile:
                self.config.write(configfile)

            # Показываем информацию о сохранении (если включена отладка)
            try:
                if self.config.getboolean('SETTINGS', 'show_debug_info', fallback=False):
                    console.print_success(i18n.t("config.saved_to", path=self.config_path))
            except ValueError:
                pass

            return True

        except Exception as e:
            console.print_error(i18n.t("config.save_error", error=e))
            return False

    def create_directories(self) -> None:
        """Создает необходимые директории, если их нет."""
        try:
            auto_create = self.config.getboolean('SETTINGS', 'auto_create_dirs', fallback=True)
            if not auto_create:
                return
        except ValueError:
            pass

        # Список директорий для создания
        directories_to_create = []

        # Добавляем основные рабочие директории
        for section in ['DIRECTORIES']:
            if section in self.config:
                for key, value in self.config[section].items():
                    if value:  # Проверяем, что значение не пустое
                        # Нормализуем путь
                        dir_path = self.normalize_path(value)
                        directories_to_create.append(dir_path)

        # Добавляем директории из путей к файлам
        for section in ['FILES', 'PATHS']:
            if section in self.config:
                for key, value in self.config[section].items():
                    if value and any(ext in key.lower() for ext in ['.txt', '.xspf', '.log']):
                        # Нормализуем путь
                        file_path = self.normalize_path(value)
                        dir_path = os.path.dirname(file_path)
                        if dir_path:  # Проверяем, что директория не пустая
                            directories_to_create.append(dir_path)

        # Создаем уникальные директории
        unique_dirs = set(directories_to_create)

        # Создаем каждую директорию
        for directory in unique_dirs:
            try:
                if directory and not os.path.exists(directory):
                    os.makedirs(directory, exist_ok=True)
                    # Показываем информацию (если включена отладка)
                    try:
                        if self.config.getboolean('SETTINGS', 'show_debug_info', fallback=False):
                            print("[MKDIR] " + i18n.t("config.dir_created", path=directory))
                    except ValueError:
                        pass
            except Exception as e:
                console.print_warning(i18n.t("config.dir_create_failed", path=directory, error=e))

    def edit_config_interactively(self) -> bool:
        """Интерактивное редактирование конфигурации."""

        while True:
            print("\n" + console.colorize(i18n.t("config.actions_title"), console.Style.HEADER))
            print(i18n.t("config.action.edit"))
            print(i18n.t("config.action.show"))
            print(i18n.t("config.action.toggle_language"))
            print(i18n.t("config.action.toggle_paths"))
            print(i18n.t("config.action.path_help"))
            print(i18n.t("config.action.defaults"))
            print(i18n.t("config.action.save"))
            print(i18n.t("config.action.exit_no_save"))

            try:
                action = console.print_prompt(
                    "\n" + i18n.t("config.edit.choose_action")
                ).strip()
                print()

                if action == '1':
                    self.edit_specific_parameter()
                elif action == '2':
                    self.show_all_parameters()
                elif action == '3':
                    self.toggle_language()
                elif action == '4':
                    self.toggle_path_mode()
                elif action == '5':
                    self.show_path_help()
                elif action == '6':
                    self.restore_defaults()
                elif action == '7':
                    if self.save_config():
                        console.print_success(i18n.t("config.edit.saved"))
                        i18n.set_language(self.get_language())
                        console.print_prompt("\n" + i18n.t("common.press_enter"))
                        print()
                        return True
                    else:
                        continue
                elif action == '8':
                    console.print_info(i18n.t("config.edit.not_saved"))
                    # Перезагружаем конфиг из файла
                    self.load_config()
                    i18n.set_language(self.get_language())
                    return False
                else:
                    console.print_error(i18n.t("config.edit.invalid_choice"))
            except (KeyboardInterrupt, EOFError):
                print()
                console.print_info(i18n.t("config.edit.cancelled"))
                self.load_config()  # Перезагружаем из файла
                i18n.set_language(self.get_language())
                return False
            except Exception as e:
                console.print_error(i18n.t("config.edit.error", error=e))

    def edit_specific_parameter(self) -> None:
        """Изменение конкретного параметра."""
        border_width = self.CONFIG_CREATION_HEADER_WIDTH_60
        console.print_section(i18n.t("config.param.title"), width=border_width)

        # Показываем доступные секции
        sections = list(self.config.sections())
        if not sections:
            console.print_info(i18n.t("config.param.no_sections"))
            return

        print(console.colorize(i18n.t("config.param.sections_title"), console.Style.HEADER))
        for i, section in enumerate(sections, 1):
            print(f"{i}. [{section}]")

        try:
            # Выбор секции
            section_choice = console.print_prompt(
                "\n" + i18n.t("config.param.choose_section")
            ).strip()
            print()
            if section_choice == '0':
                return

            section_idx = int(section_choice) - 1
            if not (0 <= section_idx < len(sections)):
                console.print_error(i18n.t("config.param.invalid_section"))
                return

            section = sections[section_idx]

            # Показываем параметры в секции
            print(console.colorize(
                i18n.t("config.param.section_params", section=section),
                console.Style.HEADER,
            ))
            keys = list(self.config[section].keys())
            if not keys:
                console.print_info(i18n.t("config.param.no_params"))
                return

            for i, key in enumerate(keys, 1):
                value = self.config[section][key]
                print(f"{i}. {key} = {value}")

            # Выбор параметра
            key_choice = console.print_prompt(
                "\n" + i18n.t("config.param.choose_param")
            ).strip()
            print()
            if key_choice == '0':
                return

            key_idx = int(key_choice) - 1
            if not (0 <= key_idx < len(keys)):
                console.print_error(i18n.t("config.param.invalid_param"))
                return

            key = keys[key_idx]
            old_value = self.config[section][key]

            # Получаем новое значение
            print(i18n.t("config.param.current_value", value=old_value))
            new_value = console.print_prompt(
                i18n.t("config.param.enter_value", key=key)
            ).strip()
            print()

            if new_value == '':
                console.print_info(i18n.t("config.param.unchanged"))
                return

            # Устанавливаем новое значение
            self.config[section][key] = new_value
            console.print_success(i18n.t("config.param.changed", key=key))

            # Если изменили настройку языка — применяем сразу
            if section == 'SETTINGS' and key == 'language':
                applied = i18n.set_language(new_value)
                self.config[section][key] = applied
                console.print_success(i18n.t("config.language.changed",
                                             language=i18n.language_name(applied)))
                console.print_note(i18n.t("config.param.reload_needed"))

            # Если изменили настройку путей, обновляем режим
            if section == 'SETTINGS' and key == 'use_relative_paths':
                console.print_warning(i18n.t("config.param.path_mode_changed"))
                console.print_note(i18n.t("config.param.reload_needed"))

        except ValueError:
            console.print_error(i18n.t("config.param.enter_number"))
        except Exception as e:
            console.print_error(i18n.t("config.edit.error", error=e))

    def show_all_parameters(self, show_absolute: bool = None) -> None:
        """Показывает все параметры конфигурации."""
        header_width = self.CONFIG_CREATION_HEADER_WIDTH_60
        console.print_section(i18n.t("config.current.title"), width=header_width)

        # Определяем, показывать ли абсолютные пути
        if show_absolute is None:
            show_absolute = not self.is_relative_display_enabled()

        print(i18n.t("common.program_directory", path=self.exe_dir))
        print(i18n.t("config.file_label", path=self.config_path))
        mode = (i18n.t("config.mode.absolute") if show_absolute
                else i18n.t("config.mode.relative"))
        print(i18n.t("config.current.display_mode", mode=mode))

        for section in self.config.sections():
            print("\n" + console.colorize(f"[{section}]", console.Style.HEADER))
            for key, value in self.config[section].items():
                # Для путей показываем в выбранном формате (рабочие пути остаются абсолютными)
                if _is_path_option(section, key):
                    normalized = self.normalize_path(str(value))
                    if show_absolute:
                        display_value = normalized
                    else:
                        display_value = self.denormalize_path(normalized)
                    print(f"{key} = {display_value}")
                else:
                    print(f"{key} = {value}")

        console.print_prompt("\n" + i18n.t("common.press_enter"))
        print()

    def restore_defaults(self) -> None:
        """Восстанавливает значения по умолчанию."""
        header_width = self.CONFIG_CREATION_HEADER_WIDTH_60
        console.print_section(i18n.t("config.defaults.title"), width=header_width)

        console.print_warning(i18n.t("config.defaults.warning"))
        confirm = console.print_prompt(i18n.t("config.defaults.confirm")).strip().lower()
        print()

        if confirm in ['y', 'yes', 'д', 'да']:
            # Заменяем текущую конфигурацию на дефолтную
            self.config = configparser.ConfigParser()
            for section, options in self.default_config.items():
                self.config[section] = {}
                for key, value in options.items():
                    # Сохраняем пути как относительные для читаемости
                    if _is_path_option(section, key):
                        self.config[section][key] = self.denormalize_path(str(value))
                    else:
                        self.config[section][key] = str(value)

            console.print_success(i18n.t("config.defaults.done"))
            console.print_note(i18n.t("config.defaults.save_hint"))
        else:
            console.print_info(i18n.t("config.defaults.cancelled"))

    def toggle_path_mode(self) -> None:
        """Переключает режим отображения путей (не меняя рабочие абсолютные пути)."""
        try:
            current_mode = self.is_relative_display_enabled()
            new_mode = not current_mode

            self.config['SETTINGS']['use_relative_paths'] = 'yes' if new_mode else 'no'

            console.print_success(i18n.t("config.path_mode.changed"))
            mode_name = (i18n.t("config.mode.relative") if new_mode
                         else i18n.t("config.mode.absolute"))
            console.print_note(i18n.t("config.path_mode.now", mode=mode_name))
            console.print_note(i18n.t("config.path_mode.save_reload"))

        except Exception as e:
            console.print_error(i18n.t("config.path_mode.error", error=e))

    def toggle_language(self) -> None:
        """Переключает язык интерфейса между English и Russian."""
        try:
            current = self.get_language()
            new_language = 'ru' if current == 'en' else 'en'
            if 'SETTINGS' not in self.config:
                self.config['SETTINGS'] = {}
            self.config['SETTINGS']['language'] = new_language
            i18n.set_language(new_language)
            console.print_success(i18n.t("config.language.changed",
                                         language=i18n.language_name(new_language)))
            console.print_note(i18n.t("config.language.save_hint"))
        except Exception as e:
            console.print_error(i18n.t("config.edit.error", error=e))

    def get_all_settings(self) -> Dict[str, Dict[str, str]]:
        """Возвращает все настройки в виде словаря."""
        result = {}
        for section in self.config.sections():
            result[section] = dict(self.config[section])
        return result

    def check_file_exists(self, section: str, option: str) -> tuple[bool, str]:
        """Проверяет существование файла по указанному параметру."""
        try:
            path = self.get_path(section, option)
            exists = os.path.exists(path)
            return exists, path
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError, TypeError, OSError):
            return False, ''

    def reload_config(self) -> bool:
        """Принудительная перезагрузка конфигурации из файла."""
        return self.load_config()


# Глобальный экземпляр менеджера конфигурации
config_manager = ConfigManager()


# Функции для удобного доступа к конфигурации
def get_config_value(section: str, option: str) -> str:
    """Получить значение из конфигурации (пути — всегда абсолютные)."""
    return config_manager.get_path(section, option)


def set_config_value(section: str, option: str, value: str, make_relative: bool = None) -> None:
    """Установить значение в конфигурации."""
    config_manager.set_path(section, option, value, make_relative)


def save_config() -> bool:
    """Сохранить конфигурацию в файл."""
    return config_manager.save_config()


def load_config() -> bool:
    """Загрузить конфигурацию из файла."""
    return config_manager.load_config()


def create_directories() -> None:
    """Создать необходимые директории."""
    config_manager.create_directories()


# Автоматически загружаем конфигурацию при импорте модуля (если файл уже есть)
if os.path.exists(config_manager.config_path):
    load_config()
