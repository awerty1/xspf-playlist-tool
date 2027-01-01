"""
Конфигурационный модуль для работы с XSPF плейлистами.
Использует config.ini файл для хранения настроек.
"""

import styling_constants as sc
from config_manager import get_config_value, config_manager


# ========== ФУНКЦИИ ДЛЯ ПОЛУЧЕНИЯ АКТУАЛЬНЫХ ПУТЕЙ ==========

def get_first_playlist_path() -> str:
    """Получить путь к первому плейлисту."""
    return get_config_value(sc.SECTION_PATHS, sc.PARAM_FIRST_PLAYLIST)


def get_second_playlist_path() -> str:
    """Получить путь ко второму плейлисту."""
    return get_config_value(sc.SECTION_PATHS, sc.PARAM_SECOND_PLAYLIST)


def get_diff_playlist_path() -> str:
    """Получить путь к плейлисту с различиями."""
    return get_config_value(sc.SECTION_PATHS, sc.PARAM_DIFF_PLAYLIST)


def get_new_path() -> str:
    """Получить путь для простой замены."""
    return get_config_value(sc.SECTION_PATHS, sc.PARAM_NEW_PATH)


def get_directory_path() -> str:
    """Получить путь для умного поиска."""
    return get_config_value(sc.SECTION_PATHS, sc.PARAM_DIRECTORY_PATH)


def get_saved_file_path() -> str:
    """Получить путь к файлу с сохраненными ссылками."""
    return get_config_value(sc.SECTION_FILES, sc.PARAM_SAVED_FILE)


def get_xspf_diff_path() -> str:
    """Получить путь к файлу различий."""
    return get_config_value(sc.SECTION_FILES, sc.PARAM_XSPF_DIFF)


def get_not_found_path() -> str:
    """Получить путь к файлу ненайденных файлов."""
    return get_config_value(sc.SECTION_FILES, sc.PARAM_NOT_FOUND)


def get_playlists_dir() -> str:
    """Получить директорию плейлистов."""
    return get_config_value(sc.SECTION_DIRECTORIES, sc.PARAM_PLAYLISTS_DIR)


def get_playlists_edited_dir() -> str:
    """Получить директорию отредактированных плейлистов."""
    return get_config_value(sc.SECTION_DIRECTORIES, sc.PARAM_PLAYLISTS_EDITED_DIR)


def get_broken_links_dir() -> str:
    """Получить директорию сломанных ссылок."""
    return get_config_value(sc.SECTION_DIRECTORIES, sc.PARAM_BROKEN_LINKS_DIR)


def get_merged_playlist_path() -> str:
    """Получить путь к объединённому плейлисту."""
    return get_config_value(sc.SECTION_FILES, sc.PARAM_MERGED_PLAYLIST)


def get_display_path(section: str, option: str) -> str:
    """Получить путь только для отображения в консоли (с учётом use_relative_paths)."""
    return config_manager.get_display_path(section, option)


def update_paths_from_config() -> bool:
    """Перезагружает config.ini и заново создаёт рабочие директории."""
    if not config_manager.load_config():
        return False
    config_manager.create_directories()
    return True
