"""
Вспомогательные функции для работы с плейлистами.
"""

import os
import time
import html
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Tuple, List
from dataclasses import dataclass

import console
import i18n
import styling_constants as sc


@dataclass
class PlaylistPath:
    """Структура для хранения пути к файлу в плейлисте."""
    path_to_file: str


def get_filename(path: str) -> str:
    """Получить имя файла с расширением."""
    return os.path.basename(path)


def get_file_path_and_filename_wo_ext(path: str) -> Tuple[str, str]:
    """Получить путь к директории и имя файла без расширения."""
    directory = os.path.dirname(path)
    filename_wo_ext = os.path.splitext(os.path.basename(path))[0]
    return directory, filename_wo_ext


def get_unique_path(file_path: str) -> str:
    """
    Вернуть путь, не занятый существующим файлом или папкой.
    Если file_path свободен, возвращается он же; иначе добавляется суффикс
    _1, _2, ... перед расширением: report.txt -> report_1.txt -> report_2.txt.
    """
    if not os.path.lexists(file_path):
        return file_path

    base, ext = os.path.splitext(file_path)
    counter = 1
    while True:
        candidate = f"{base}_{counter}{ext}"
        if not os.path.lexists(candidate):
            return candidate
        counter += 1


def generate_multiplied_separator_line(separator: str, length: int) -> str:
    """Сгенерировать строку-разделитель заданной длины."""
    return separator * length


def get_local_tag_name(tag) -> str:
    """Возвращает локальное имя XML-тега без namespace: {uri}location -> location."""
    if not isinstance(tag, str):
        return ''
    return tag.rsplit('}', 1)[-1]


def _register_tree_namespaces(root: ET.Element) -> None:
    """Регистрирует стандартные namespace XSPF/VLC, чтобы не терять префиксы при записи."""
    uris = set()
    for elem in root.iter():
        if isinstance(elem.tag, str) and elem.tag.startswith('{'):
            uris.add(elem.tag[1:].split('}', 1)[0])
        for attr_name in elem.attrib:
            if attr_name.startswith('{'):
                uris.add(attr_name[1:].split('}', 1)[0])

    for uri in uris:
        if uri in ('http://xspf.org/ns/0/', 'https://xspf.org/ns/0/'):
            ET.register_namespace('', uri)
        elif 'videolan.org' in uri:
            ET.register_namespace('vlc', uri)


def parse_xspf_tree(playlist_path: str) -> ET.ElementTree:
    """Читает XSPF-файл в XML-дерево, поддерживая namespace, CDATA и сущности."""
    tree = ET.parse(playlist_path)
    _register_tree_namespaces(tree.getroot())
    return tree


def save_xspf_tree(tree: ET.ElementTree, output_path: str) -> None:
    """Сохраняет XML-дерево XSPF в UTF-8 с XML-декларацией."""
    body = ET.tostring(tree.getroot(), encoding='unicode')
    with open(output_path, 'w', encoding='utf-8') as output_file:
        output_file.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        output_file.write(body)
        if not body.endswith('\n'):
            output_file.write('\n')


def get_location_elements(root: ET.Element) -> List[ET.Element]:
    """Возвращает все элементы <location> (в любом namespace) в порядке документа."""
    return [
        elem for elem in root.iter()
        if get_local_tag_name(elem.tag) == 'location'
    ]


def is_absolute_file_path(path: str) -> bool:
    """Проверяет абсолютность пути с учётом Windows-дисков и UNC на любой ОС."""
    if not path:
        return False
    normalized = path.replace('\\', '/')
    if normalized.startswith('/'):
        return True
    if len(normalized) >= 2 and normalized[0].isalpha() and normalized[1] == ':':
        return True
    return os.path.isabs(path)


def resolve_playlist_location(location: str, playlist_path: str) -> str:
    """Разрешает относительный <location> относительно папки плейлиста."""
    if not location or is_absolute_file_path(location):
        return location
    playlist_dir = os.path.dirname(os.path.abspath(playlist_path))
    resolved = os.path.normpath(os.path.join(playlist_dir, location))
    return resolved.replace('\\', '/')


def read_playlist(playlist_path: str) -> List[PlaylistPath]:
    """
    Прочитать XSPF плейлист и извлечь пути к файлам.
    Поддерживает namespace, CDATA и XML-сущности (через ElementTree).
    """
    paths = []

    try:
        tree = parse_xspf_tree(playlist_path)

        for location_elem in get_location_elements(tree.getroot()):
            path = (location_elem.text or '').strip()
            # Удаляем "file:///" если присутствует
            if path.startswith('file:///'):
                path = path[8:]  # Удаляем "file:///"
            path = resolve_playlist_location(path, playlist_path)
            paths.append(PlaylistPath(path_to_file=path))

    except Exception as e:
        console.print_error(i18n.t("utils.read_playlist_error", path=playlist_path, error=e))

    return paths


def clean_file_path(path: str) -> str:
    """Очистить путь от URL-encoded символов."""

    # Декодируем HTML entities (&#39; -> ', &amp; -> &)
    cleaned = html.unescape(path)

    # Декодируем ВСЕ URL-encoded символы через urllib.parse.unquote
    cleaned = urllib.parse.unquote(cleaned)

    # Нормализуем слэши для Windows
    cleaned = cleaned.replace('\\', '/')

    return cleaned


def find_file_in_directory(file_name: str, directory_path: str) -> List[str]:
    """
    Найти файл в директории и всех поддиректориях.
    Возвращает список полных путей ко всем найденным файлам.
    """
    found_paths = []

    for root, dirs, files in os.walk(directory_path):
        for file in files:
            if file == file_name:
                found_paths.append(os.path.join(root, file))

    return found_paths


def write_xspf_header(output_file) -> None:
    """Записать заголовок XSPF файла."""
    output_file.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    output_file.write('<playlist xmlns="https://xspf.org/ns/0/" '
                      'xmlns:vlc="https://www.videolan.org/vlc/playlist/ns/0/" version="1">\n')
    output_file.write(f"\t<title>{i18n.t('xspf.default_title')}</title>\n")
    output_file.write('\t<trackList>\n')


def write_xspf_track(output_file, track_id: int, file_path: str) -> None:
    """Записать трек в XSPF файл."""
    output_file.write(f'\t\t<track>\n')
    output_file.write(f'\t\t\t<location>file:///{file_path}</location>\n')
    output_file.write(f'\t\t\t<duration>0</duration>\n')
    output_file.write(f'\t\t\t<extension application="https://www.videolan.org/vlc/playlist/0">\n')
    output_file.write(f'\t\t\t\t<vlc:id>{track_id}</vlc:id>\n')
    output_file.write(f'\t\t\t</extension>\n')
    output_file.write(f'\t\t</track>\n')


def write_xspf_footer(output_file, track_count: int) -> None:
    """Записать завершающую часть XSPF файла."""
    output_file.write('\t</trackList>\n')
    output_file.write('\t<extension application="https://www.videolan.org/vlc/playlist/0">\n')
    for j in range(track_count):
        output_file.write(f'\t\t<vlc:item tid="{j}"/>\n')
    output_file.write('\t</extension>\n')
    output_file.write('</playlist>\n')


# Класс для сбора статистики
class Statistics:
    """Класс для сбора и отображения статистики."""

    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.total_files = 0
        self.broken_links = 0
        self.working_links = 0
        self.not_found_files = 0
        self.found_files = 0
        self.differences_found = 0
        self.duplicates_found = 0
        self.operation_name = ""

    def start_operation(self, name: str):
        """Начать отсчет для операции."""
        # import time
        self.operation_name = name
        self.start_time = time.time()

    def end_operation(self):
        """Завершить операцию и показать статистику."""

        # Проверяем, что операция была начата
        if self.start_time is None:
            console.print_warning(i18n.t("stats.not_started"))
            self.reset()
            return

        self.end_time = time.time()

        try:
            duration = self.end_time - self.start_time

            separator_line = generate_multiplied_separator_line(sc.STATS_SEPARATOR_CHAR,
                                                                sc.STATS_SEPARATOR_LENGTH)
            print(f"\n{separator_line}")
            print(console.colorize(
                i18n.t("stats.title", name=self.operation_name), console.Style.HEADER
            ))
            print(f"{separator_line}")

            if self.total_files >= 0:
                print(i18n.t("stats.total_tracks", count=self.total_files))
            if self.broken_links > 0 or self.working_links > 0:
                broken_pct = (self.broken_links / self.total_files * 100) if self.total_files > 0 else 0
                working_pct = (self.working_links / self.total_files * 100) if self.total_files > 0 else 0
                print(i18n.t("stats.broken", count=self.broken_links, pct=broken_pct))
                print(i18n.t("stats.working", count=self.working_links, pct=working_pct))
            if self.not_found_files > 0:
                percentage = (self.not_found_files / self.total_files * 100) if self.total_files > 0 else 0
                print(i18n.t("stats.not_found", count=self.not_found_files, pct=percentage))
            if self.found_files > 0:
                percentage = (self.found_files / self.total_files * 100) if self.total_files > 0 else 0
                print(i18n.t("stats.found", count=self.found_files, pct=percentage))
            if self.differences_found > 0:
                print(i18n.t("stats.differences", count=self.differences_found))
            if self.duplicates_found > 0:
                print(i18n.t("stats.duplicates", count=self.duplicates_found))

            print("\n" + i18n.t("stats.duration",
                                duration=format(duration, sc.DURATION_FORMAT)))
            print(f"{separator_line}")

        except Exception as e:
            console.print_warning(i18n.t("stats.print_error", error=e))
        finally:
            # Сброс статистики всегда выполняется
            self.reset()

    def reset(self):
        """Сбросить статистику."""
        self.start_time = None
        self.end_time = None
        self.total_files = 0
        self.broken_links = 0
        self.working_links = 0
        self.not_found_files = 0
        self.found_files = 0
        self.differences_found = 0
        self.duplicates_found = 0
        self.operation_name = ""
