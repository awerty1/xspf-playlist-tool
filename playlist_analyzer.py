"""
Основные функции для анализа и редактирования XSPF плейлистов.
"""

import datetime
import json
import os
import re
import shutil
import time
import traceback
import urllib.parse
from collections import defaultdict

import styling_constants as sc
from config import get_playlists_edited_dir, get_saved_file_path
from utils import (
    PlaylistPath,
    Statistics,
    clean_file_path,
    find_file_in_directory,
    get_file_path_and_filename_wo_ext,
    get_filename,
    get_unique_path,
    read_playlist,
    write_xspf_footer,
    write_xspf_header,
    write_xspf_track,
)

# Глобальная статистика
stats = Statistics()


def _ensure_parent_dir(file_path: str) -> None:
    """Создаёт родительскую директорию для файла, если её ещё нет."""
    parent = os.path.dirname(file_path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def _encode_location(path: str) -> str:
    """Нормализует путь и URL-кодирует его для записи в тег <location>."""
    normalized = path.replace('\\', '/').rstrip('/')
    return urllib.parse.quote(normalized, safe='/:')


def get_diff_manifest_path(diff_output_path: str) -> str:
    """Возвращает путь к JSON-манифесту различий рядом с текстовым отчётом."""
    return os.path.splitext(diff_output_path)[0] + '.json'


def _get_unique_diff_output_path(diff_output_path: str) -> str:
    """Подбирает свободное имя для пары «текстовый отчёт + JSON-манифест»."""
    candidate = diff_output_path
    base, ext = os.path.splitext(diff_output_path)
    counter = 0
    while (os.path.lexists(candidate)
           or os.path.lexists(get_diff_manifest_path(candidate))):
        counter += 1
        candidate = f"{base}_{counter}{ext}"
    return candidate


def _find_latest_diff_manifest(diff_file_path: str) -> str | None:
    """Находит JSON-манифест последнего сравнения (xspf_diff.json, xspf_diff_1.json, ...)."""
    directory = os.path.dirname(diff_file_path) or '.'
    if not os.path.isdir(directory):
        return None

    base_name = os.path.splitext(os.path.basename(diff_file_path))[0]
    pattern = re.compile(rf'^{re.escape(base_name)}(?:_(\d+))?\.json$')
    best_path = None
    best_key = (-1, -1.0, '')

    try:
        entries = list(os.scandir(directory))
    except OSError:
        return None

    for entry in entries:
        match = pattern.match(entry.name)
        if not match or not entry.is_file():
            continue
        suffix = int(match.group(1)) if match.group(1) else 0
        try:
            mtime = entry.stat().st_mtime
        except OSError:
            mtime = 0.0
        key = (suffix, mtime, entry.name)
        if key > best_key:
            best_key = key
            best_path = entry.path

    return best_path


def print_progress_bar(iteration: int, total: int, prefix: str = '',
                       suffix: str = '', length: int = sc.PROGRESS_BAR_LENGTH, fill: str = '█'):
    """Печатает прогресс-бар."""
    percent = "{0:.1f}".format(100 * (iteration / float(total)))
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end='\r' if iteration != total else '\n')


def analyze_playlist(playlist_path: str) -> None:
    """
    Анализ сломанных путей до файла.
    Создает отчет в broken_links.txt.
    """

    stats.start_operation("Анализ сломанных ссылок")

    try:
        playlist_paths = read_playlist(playlist_path)
        stats.total_files = len(playlist_paths)

        if not playlist_paths:
            print(f"[X] Не удалось прочитать пути из плейлиста: {playlist_path}")
            stats.end_operation()
            return

        playlist_filename = get_filename(playlist_path)

        print(f"\nАнализируемый плейлист: {playlist_filename}")
        print(f"Всего файлов для проверки: {stats.total_files}")

        # Определяем ширину консоли для форматирования
        try:
            console_width = shutil.get_terminal_size().columns - 10  # Отступы
            console_width = min(console_width, sc.MAX_CONSOLE_WIDTH)  # Максимальная ширина
        except (OSError, ValueError):
            console_width = sc.DEFAULT_CONSOLE_WIDTH_IF_FAILED  # Стандартная ширина по умолчанию

        broken_links = []
        working_links = []

        print("\nПроверка файлов...")

        # Проверяем все пути
        for i, link in enumerate(playlist_paths):
            decoded_path = clean_file_path(link.path_to_file)
            exists = os.path.exists(decoded_path)

            if exists:
                working_links.append(link)
            else:
                broken_links.append(link)

            # Показываем прогресс
            if i % sc.ANALYSIS_PROGRESS_UPDATE_INTERVAL == 0 or i == len(playlist_paths) - 1:
                print_progress_bar(i + 1, len(playlist_paths),
                                   prefix='Проверка ссылок:',
                                   suffix=f'{i + 1}/{len(playlist_paths)}')

        stats.broken_links = len(broken_links)
        stats.working_links = len(working_links)

        # Записываем отчет в файл (не перезаписывая существующий)
        report_path = get_unique_path(get_saved_file_path())
        _ensure_parent_dir(report_path)

        with open(report_path, 'w', encoding='utf-8') as output_file:
            # Заголовок отчета
            output_file.write(f"Отчет анализа плейлиста: {playlist_filename}\n")
            output_file.write(f"Дата создания: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            output_file.write(f"Всего файлов: {stats.total_files}\n")
            output_file.write(f"Рабочих ссылок: {stats.working_links}\n")
            output_file.write(f"Сломанных ссылок: {stats.broken_links}\n")
            output_file.write("=" * sc.REPORT_HEADER_WIDTH + "\n\n")

            if broken_links:
                output_file.write(f"СЛОМАННЫЕ ССЫЛКИ ({len(broken_links)}):\n\n")
                for i, link in enumerate(broken_links, 1):
                    # Декодируем путь для читаемости
                    clean_path = clean_file_path(link.path_to_file)
                    output_file.write(f"{i:3d}. {clean_path}\n")

            if working_links:
                output_file.write(f"\n{'=' * sc.REPORT_HEADER_WIDTH}\n\n")
                output_file.write(f"РАБОЧИЕ ССЫЛКИ ({len(working_links)}):\n\n")
                for i, link in enumerate(working_links, 1):
                    clean_path = clean_file_path(link.path_to_file)
                    output_file.write(f"{i:3d}. {clean_path}\n")

        # Вывод результатов в консоль
        print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        print(f"РЕЗУЛЬТАТЫ АНАЛИЗА: {playlist_filename}")
        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

        # Отображение сломанных ссылок
        if broken_links:
            print(f"\n[!] СЛОМАННЫЕ ССЫЛКИ ({len(broken_links)}):")

            # Определяем, сколько ссылок показывать полностью
            links_to_show = min(len(broken_links), sc.MAX_BROKEN_LINKS_TO_SHOW_FULL)

            for i, link in enumerate(broken_links[:links_to_show], 1):
                # Декодируем путь
                clean_path = clean_file_path(link.path_to_file)

                print(f"\n  {i:2d}. ", end="")

                # Показываем путь, разбивая на строки если нужно
                if len(clean_path) <= console_width - 6:  # 6 символов на номер и отступ
                    print(clean_path)
                else:
                    # Разбиваем путь на директорию и файл
                    dir_part = os.path.dirname(clean_path)
                    file_part = os.path.basename(clean_path)

                    if dir_part:
                        print(f"{dir_part}/")
                        print(f"     {file_part}")
                    else:
                        print(clean_path)

            # Если есть еще ссылки, показываем их свернуто
            if len(broken_links) > links_to_show:
                print(f"\n  ... и еще {len(broken_links) - links_to_show} ссылок")

                # Показываем первые несколько символов остальных ссылок
                for i in range(links_to_show, min(links_to_show + 3, len(broken_links))):
                    clean_path = clean_file_path(broken_links[i].path_to_file)
                    filename = os.path.basename(clean_path)
                    print(f"  {i + 1:2d}. .../{filename}")

                if len(broken_links) > links_to_show + 3:
                    print(f"  ...")
        else:
            print(f"\n[✓] СЛОМАННЫХ ССЫЛОК НЕ НАЙДЕНО")

        # Информация о файле отчета
        print(f"\nОтчет сохранен:")
        report_size = os.path.getsize(report_path) if os.path.exists(report_path) else 0
        print(f"   Файл: {report_path}")
        print(f"   Размер: {report_size:,} байт")

        # Совет по исправлению
        if broken_links:
            print(f"\nРЕКОМЕНДАЦИИ:")
            print(f"   1. Проверьте существование указанных файлов")
            print(f"   2. Используйте 'Умную замену путей' (пункт 3 в меню)")
            print(f"   3. Проверьте права доступа к файлам")

        print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        stats.end_operation()

    except FileNotFoundError as e:
        print(f"[X] Файл не найден: {e}")
        stats.end_operation()
    except PermissionError as e:
        print(f"[X] Ошибка доступа: {e}")
        stats.end_operation()
    except Exception as e:
        print(f"[X] Ошибка при анализе плейлиста: {e}")
        traceback.print_exc()
        stats.end_operation()


def replace_path_simple(playlist_path: str, new_path: str) -> None:
    """
    Простая замена путей до файла.
    Создает новый плейлист с суффиксом _siedited.xspf.
    """

    stats.start_operation("Простая замена путей")

    try:
        # Проверяем существование исходного файла
        if not os.path.exists(playlist_path):
            print(f"[X] Файл не найден: {playlist_path}")
            return

        directory, filename_wo_ext = get_file_path_and_filename_wo_ext(playlist_path)
        output_filename = f"{filename_wo_ext}_siedited.xspf"

        playlists_edited_dir = get_playlists_edited_dir()
        # os.path.join автоматически использует правильный разделитель для ОС
        output_path = get_unique_path(os.path.join(playlists_edited_dir, output_filename))

        # Создаем директорию если её нет
        _ensure_parent_dir(output_path)
        display_output_path = output_path.replace(os.sep, '/')

        print(f"\nИсходный плейлист: {playlist_path}")
        print(f"Новый путь: {new_path}")
        print(f"Выходной файл: {display_output_path}")

        # Читаем исходный файл
        with open(playlist_path, 'r', encoding='utf-8') as input_file:
            content = input_file.read()

        # Подсчет треков
        track_pattern = r'<track>'
        tracks = re.findall(track_pattern, content, re.IGNORECASE)
        total_tracks = len(tracks)

        if total_tracks == 0:
            print("[!] В плейлисте не найдено треков")
            return

        print(f"\nВсего треков для обработки: {total_tracks}")

        # Нормализуем и убираем лишние слэши в конце один раз
        normalized_new_path = new_path.replace('\\', '/').rstrip('/')
        # URL-кодируем путь один раз
        encoded_base_path = urllib.parse.quote(normalized_new_path, safe='/:')

        def replace_location(item_match):
            full_path_raw = item_match.group(1)

            # Имя файла: декодируем из URL/HTML и заново кодируем для URL
            filename_decoded = os.path.basename(clean_file_path(full_path_raw))
            filename_encoded = urllib.parse.quote(filename_decoded, safe='')

            # Собираем полный URL для нового <location>
            full_url = f"{encoded_base_path}/{filename_encoded}"
            return f'<location>file:///{full_url}</location>'

        pattern = r'<location[^>]*>(.*?)</location>'

        # Находим все совпадения для подсчета прогресса
        matches = list(re.finditer(pattern, content, re.IGNORECASE | re.DOTALL))

        print("\nЗамена путей...")

        # Обрабатываем с прогрессом
        result_parts = []
        last_pos = 0

        for i, match in enumerate(matches):
            result_parts.append(content[last_pos:match.start()])
            result_parts.append(replace_location(match))
            last_pos = match.end()

            # Обновляем прогресс каждые 5 треков
            if i % sc.ANALYSIS_PROGRESS_UPDATE_INTERVAL == 0 or i == len(matches) - 1:
                print_progress_bar(i + 1, len(matches),
                                   prefix='Обработка:',
                                   suffix=f'{i + 1}/{len(matches)}')

        result_parts.append(content[last_pos:])
        new_content = ''.join(result_parts)

        # Сохраняем новый файл
        with open(output_path, 'w', encoding='utf-8') as output_file:
            output_file.write(new_content)

        stats.total_files = len(matches)
        stats.working_links = len(matches)

        # Проверяем, что файл создан
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)

            def print_replacement_examples(matches_list, base_path_decoded, base_path_encoded):
                if not matches_list:
                    print(f"\n[!] Нет треков для отображения примеров.")
                    return

                print(f"{'=' * sc.STATS_SEPARATOR_WIDTH}")
                print(f"\nЗАМЕНЕННЫЕ ПУТИ:")
                print(f"{'=' * sc.STATS_SEPARATOR_WIDTH}")

                # Находим несколько примеров
                sample_matches = matches_list[:min(sc.MAX_REPLACEMENT_EXAMPLES, len(matches_list))]

                for ex_i, ex_match in enumerate(sample_matches, 1):
                    old_path_raw = ex_match.group(1)  # Сырой путь из плейлиста

                    # Удаляем file:/// если есть
                    if old_path_raw.startswith('file:///'):
                        old_path_raw_no_proto = old_path_raw[8:]
                    else:
                        old_path_raw_no_proto = old_path_raw

                    # Декодируем старый путь для читаемости
                    old_path_decoded = clean_file_path(old_path_raw_no_proto)

                    # Декодируем имя файла и кодируем его для плейлиста
                    filename_decoded = os.path.basename(old_path_decoded)
                    filename_raw = urllib.parse.quote(filename_decoded, safe='')

                    # Формируем новые пути для отображения
                    new_full_path_decoded = f"{base_path_decoded}/{filename_decoded}"
                    new_full_path_encoded = f"file:///{base_path_encoded}/{filename_raw}"

                    print(f"\n  {ex_i}. {filename_decoded}")

                    # Старый путь
                    print(f"     Старый путь: {old_path_decoded}")

                    # Новый путь в плейлисте
                    print(f"     Новый путь (в плейлисте): {new_full_path_encoded}")

                    print(f"     Новый путь (декодированный): {new_full_path_decoded}")

            # Вывод результатов
            print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
            print(f"РЕЗУЛЬТАТЫ:")
            print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

            print(f"\n[✓] ЗАМЕНА ВЫПОЛНЕНА УСПЕШНО")
            print(f"\nОбработано треков: {len(matches)}")
            print(f"Новый плейлист: {display_output_path}")
            print(f"Размер файла: {file_size:,} байт")

            # Примеры замененных путей (первые 3)
            print_replacement_examples(
                matches,
                normalized_new_path,  # base_path_decoded
                encoded_base_path  # base_path_encoded
            )

            # Информация о кодировании
            print(f"\nИНФОРМАЦИЯ:")
            print(f"  • Старые пути: отображаются без file:///")
            print(f"  • Новые пути в плейлисте: сохраняются с file:/// и URL-encoding")
            print(f"  • Новые пути для просмотра: показываются декодированными")

        else:
            print(f"\n[X] ОШИБКА: Файл не был создан: {display_output_path}")  # Используем отформатированный путь
            stats.end_operation()
            return

        stats.end_operation()

    except FileNotFoundError as e:
        print(f"[X] Файл не найден: {e}")
        stats.end_operation()
    except PermissionError as e:
        print(f"[X] Ошибка доступа: {e}")
        print(f"   Убедитесь, что у вас есть права на запись.")
        stats.end_operation()
    except Exception as e:
        print(f"[X] Ошибка при замене путей: {e}")
        traceback.print_exc()
        stats.end_operation()


def replace_path_smart(playlist_path: str, directory_path: str, not_found_path: str) -> None:
    """
    Умная замена путей до файла.
    Ищет файлы по имени в указанной директории и поддиректориях.
    """
    stats.start_operation("Умная замена путей")

    try:
        directory, filename_wo_ext = get_file_path_and_filename_wo_ext(playlist_path)
        output_filename = f"{filename_wo_ext}_smedited.xspf"

        playlists_edited_dir = get_playlists_edited_dir()
        output_path = get_unique_path(os.path.join(playlists_edited_dir, output_filename))

        with open(playlist_path, 'r', encoding='utf-8') as file:
            content = file.read()

        # Подсчет треков
        track_pattern = r'<track>'
        tracks = re.findall(track_pattern, content, re.IGNORECASE)
        stats.total_files = len(tracks)

        found_files = defaultdict(list)
        not_found_files = []
        duplicates_count = 0
        replaced_count = 0

        print(f"\nИспользуется папка для поиска: {directory_path}")
        print(f"Всего треков для обработки: {stats.total_files}")

        def replace_location_smart(location_match):
            nonlocal duplicates_count, found_files, not_found_files, replaced_count
            location_tag = location_match.group(0)
            file_path = location_match.group(1)

            # Имя файла: работаем и с '/', и с '\', декодируем URL/HTML-сущности
            inner_file_name = os.path.basename(clean_file_path(file_path))
            found_paths = find_file_in_directory(inner_file_name, directory_path)

            if found_paths:
                found_files[inner_file_name].extend(found_paths)
                if len(found_paths) > 1:
                    duplicates_count += 1

                new_path = found_paths[0].replace('\\', '/')
                new_path = urllib.parse.quote(new_path, safe='/:')
                stats.found_files += 1
                replaced_count += 1
                return f'<location>file:///{new_path}</location>'
            else:
                not_found_files.append(f"{directory_path}/{inner_file_name}")
                stats.not_found_files += 1
                return location_tag

        pattern = r'<location[^>]*>(.*?)</location>'

        # Обрабатываем по одному для отображения прогресса
        matches = list(re.finditer(pattern, content, re.IGNORECASE | re.DOTALL))

        result_parts = []
        last_pos = 0

        # Показываем прогресс только один раз
        if len(matches) > 0:
            for i, match in enumerate(matches):
                result_parts.append(content[last_pos:match.start()])
                result_parts.append(replace_location_smart(match))
                last_pos = match.end()

                if i % sc.SMART_REPLACE_PROGRESS_UPDATE_INTERVAL == 0 or i == len(matches) - 1:
                    print_progress_bar(i + 1, len(matches),
                                       prefix='Поиск файлов:',
                                       suffix=f'{i + 1}/{len(matches)}')

        result_parts.append(content[last_pos:])
        new_content = ''.join(result_parts)

        # Новый плейлист сохраняем только если хотя бы один путь реально заменён
        if replaced_count > 0:
            _ensure_parent_dir(output_path)
            with open(output_path, 'w', encoding='utf-8') as output_file:
                output_file.write(new_content)

        # Отчет о ненайденных файлах (не перезаписывая существующий)
        not_found_path = get_unique_path(not_found_path)
        _ensure_parent_dir(not_found_path)
        with open(not_found_path, 'w', encoding='utf-8') as nf_file:
            if not_found_files:
                nf_file.write(f"Отсутствующие файлы: {len(not_found_files)}\n\n")
                for nf_file_path in not_found_files:
                    nf_file.write(f"{nf_file_path}\n")
            else:
                nf_file.write("Отсутствующих файлов не найдено!\n")

            if duplicates_count > 0:
                nf_file.write(f"\nНайдено дубликатов: {duplicates_count}\n")
                for file_name, paths in found_files.items():
                    if len(paths) > 1:
                        nf_file.write(f"\nФайл \"{file_name}\" найден в:\n")
                        for path in paths:
                            nf_file.write(f"  {path}\n")

        # Улучшенный вывод результатов
        print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        print(f"РЕЗУЛЬТАТЫ УМНОЙ ЗАМЕНЫ")
        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

        if not_found_files:
            print(f"\n⚠  НЕНАЙДЕННЫЕ ФАЙЛЫ ({len(not_found_files)}):")
            for i, nf in enumerate(not_found_files[:sc.MAX_NOT_FOUND_FILES_TO_SHOW], 1):
                # Извлекаем только имя файла для красоты
                filename = os.path.basename(nf)
                # Декодируем URL-encoded символы если есть
                try:
                    filename = urllib.parse.unquote(filename)
                except ValueError:
                    pass
                print(f"  {i}. {filename}")
            if len(not_found_files) > sc.MAX_NOT_FOUND_FILES_TO_SHOW:
                print(f"  ... и еще {len(not_found_files) - sc.MAX_NOT_FOUND_FILES_TO_SHOW} файлов")

        if replaced_count == 0:
            print("\n[!] Ни один файл не найден: пути не изменились, новый плейлист не создан.")

        print(f"\n💾 Результаты сохранены:")
        if replaced_count > 0:
            print(f"   • Новый плейлист: {output_path}")
            print(f"   • Заменено треков: {replaced_count} из {stats.total_files}")
        else:
            print(f"   • Новый плейлист не создан (заменено треков: 0)")
        print(f"   • Отчет: {not_found_path}")
        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

        stats.duplicates_found = duplicates_count
        stats.end_operation()

    except FileNotFoundError as e:
        print(f"[X] Файл не найден: {e}")
        stats.end_operation()
    except PermissionError as e:
        print(f"[X] Ошибка доступа: {e}")
        print(f"   Убедитесь, что у вас есть права на чтение/запись.")
        stats.end_operation()
    except Exception as e:
        print(f"[X] Ошибка при умной замене путей: {e}")
        traceback.print_exc()
        stats.end_operation()


def checkin_xspf_diff(playlist_path1: str, playlist_path2: str, diff_output_path: str) -> dict:
    """
    Сравнивает два XSPF-плейлиста по нормализованным путям.
    Пишет текстовый отчёт и JSON-манифест рядом с ним (для create_new_file_with_diff).
    Возвращает словарь с результатом сравнения.
    """
    stats.start_operation("Сравнение плейлистов")
    result = {"only_in_first": [], "only_in_second": [], "all_diffs": [], "common": 0}

    try:
        playlist1 = read_playlist(playlist_path1)
        playlist2 = read_playlist(playlist_path2)

        if not playlist1 or not playlist2:
            print("[X] Ошибка при чтении плейлистов.")
            return result

        stats.total_files = len(playlist1) + len(playlist2)

        # Нормализуем пути (URL-decoding, HTML-сущности, слэши) и убираем внутренние дубли
        paths1 = list(dict.fromkeys(clean_file_path(p.path_to_file) for p in playlist1))
        paths2 = list(dict.fromkeys(clean_file_path(p.path_to_file) for p in playlist2))
        set1, set2 = set(paths1), set(paths2)

        only_in_first = [p for p in paths1 if p not in set2]
        only_in_second = [p for p in paths2 if p not in set1]
        all_diffs = only_in_first + only_in_second
        common = len(set1 & set2)

        result = {
            "only_in_first": only_in_first,
            "only_in_second": only_in_second,
            "all_diffs": all_diffs,
            "common": common,
        }
        stats.differences_found = len(all_diffs)

        diff_output_path = _get_unique_diff_output_path(diff_output_path)
        _ensure_parent_dir(diff_output_path)
        playlist1_filename = get_filename(playlist_path1)
        playlist2_filename = get_filename(playlist_path2)

        with open(diff_output_path, 'w', encoding='utf-8') as diff_file:
            diff_file.write(f"Разница между {playlist1_filename} и {playlist2_filename}:\n\n")

            if not all_diffs:
                diff_file.write("Плейлисты идентичны.\n")
            else:
                if only_in_first:
                    diff_file.write(f"Уникальные в {playlist1_filename} ({len(only_in_first)}):\n")
                    for i, path in enumerate(only_in_first, 1):
                        diff_file.write(f"{i}. {path}\n")
                    diff_file.write("\n")
                if only_in_second:
                    diff_file.write(f"Уникальные в {playlist2_filename} ({len(only_in_second)}):\n")
                    for i, path in enumerate(only_in_second, 1):
                        diff_file.write(f"{i}. {path}\n")
                    diff_file.write("\n")

            diff_file.write("\n--- Статистика ---\n")
            diff_file.write(f"Всего различий: {len(all_diffs)}\n")
            diff_file.write(f"Уникальных в {playlist2_filename}: {len(only_in_second)}\n")
            diff_file.write(f"Уникальных в {playlist1_filename}: {len(only_in_first)}\n")
            diff_file.write(f"Общие треки: {common}\n")

        # JSON-манифест, чтобы create_new_file_with_diff не парсил текст регулярками
        manifest_path = get_diff_manifest_path(diff_output_path)
        manifest = {
            "playlist1": str(playlist_path1),
            "playlist2": str(playlist_path2),
            "only_in_first": only_in_first,
            "only_in_second": only_in_second,
            "all_diffs": all_diffs,
            "common": common,
        }
        with open(manifest_path, 'w', encoding='utf-8') as manifest_file:
            json.dump(manifest, manifest_file, ensure_ascii=False, indent=2)

        print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        print(f"РЕЗУЛЬТАТЫ СРАВНЕНИЯ")
        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

        print(f"\nФайлы:")
        print(f"   • {playlist1_filename}: {len(playlist1)} треков")
        print(f"   • {playlist2_filename}: {len(playlist2)} треков")

        print(f"\nСтатистика по плейлистам:")
        print(f"   • Общие треки: {common}")
        print(f"   • Уникальные в {playlist1_filename}: {len(only_in_first)}")
        print(f"   • Уникальные в {playlist2_filename}: {len(only_in_second)}")
        print(f"   • Всего различий: {len(all_diffs)}")

        if only_in_first:
            print(f"\nУникальные в {playlist1_filename}:")
            for i, path in enumerate(only_in_first[:5], 1):
                print(f"   {i}. {os.path.basename(path)}")
            if len(only_in_first) > 5:
                print(f"   ... и еще {len(only_in_first) - 5} треков")

        if only_in_second:
            print(f"\nУникальные в {playlist2_filename}:")
            for i, path in enumerate(only_in_second[:5], 1):
                print(f"   {i}. {os.path.basename(path)}")
            if len(only_in_second) > 5:
                print(f"   ... и еще {len(only_in_second) - 5} треков")

        print(f"\nОтчет сохранен в: {diff_output_path}")
        print(f"Манифест различий: {manifest_path}")
        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        return result

    except FileNotFoundError as e:
        print(f"[X] Файл не найден: {e}")
        return result
    except PermissionError as e:
        print(f"[X] Ошибка доступа: {e}")
        return result
    except Exception as e:
        print(f"[X] Ошибка: {e}")
        traceback.print_exc()
        return result
    finally:
        stats.end_operation()


def create_new_file_with_diff(diff_file_path: str, output_playlist_path: str) -> None:
    """
    Создание нового XSPF файла с треками из различий.
    Читает JSON-манифест, созданный checkin_xspf_diff рядом с текстовым отчётом.
    """
    stats.start_operation("Создание плейлиста из различий")

    try:
        manifest_path = _find_latest_diff_manifest(diff_file_path)
        if manifest_path is None:
            if not os.path.exists(diff_file_path):
                print(f"[X] Файл не найден: {diff_file_path}")
            else:
                print(f"[X] Манифест различий не найден: {get_diff_manifest_path(diff_file_path)}")
            print(f"   Сначала выполните пункт 4 (сравнение плейлистов).")
            return

        try:
            with open(manifest_path, 'r', encoding='utf-8') as manifest_file:
                manifest = json.load(manifest_file)
        except (OSError, json.JSONDecodeError) as e:
            print(f"[X] Не удалось прочитать манифест различий: {e}")
            return

        file_paths = [
            p for p in manifest.get("all_diffs", [])
            if isinstance(p, str) and p.strip()
        ]
        stats.total_files = len(file_paths)

        if not file_paths:
            print(f"[!]  В файле различий не найдено путей к файлам.")
            print(f"   Плейлисты идентичны или различия не найдены: {manifest_path}")
            return

        print(f"Создание плейлиста из {len(file_paths)} треков...")

        output_playlist_path = get_unique_path(output_playlist_path)
        _ensure_parent_dir(output_playlist_path)
        with open(output_playlist_path, 'w', encoding='utf-8') as xspf_file:
            write_xspf_header(xspf_file)

            for i, file_path in enumerate(file_paths):
                write_xspf_track(xspf_file, i, _encode_location(file_path))

                if i % 10 == 0 or i == len(file_paths) - 1:
                    print_progress_bar(i + 1, len(file_paths),
                                       prefix='Создание плейлиста:',
                                       suffix=f'{i + 1}/{len(file_paths)}')

            write_xspf_footer(xspf_file, len(file_paths))

        if os.path.exists(output_playlist_path):
            file_size = os.path.getsize(output_playlist_path)

            print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
            print(f"✅ ПЛЕЙЛИСТ УСПЕШНО СОЗДАН")
            print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

            print(f"\n📊 СТАТИСТИКА:")
            print(f"   • Создано треков: {len(file_paths)}")
            print(f"   • Размер файла: {file_size:,} байт")
            print(f"   • Путь к файлу: {output_playlist_path}")

            print(f"\n📋 ПЕРВЫЕ ТРЕКИ:")
            for i, path in enumerate(file_paths[:sc.NUMBER_OF_TRACKS_TO_SHOW], 1):
                print(f"   {i}. {os.path.basename(path)}")

            if len(file_paths) > sc.NUMBER_OF_TRACKS_TO_SHOW:
                print(f"   ... и еще {len(file_paths) - sc.NUMBER_OF_TRACKS_TO_SHOW} треков")

            print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        else:
            print(f"\n[X] ОШИБКА: Файл не был создан: {output_playlist_path}")

    except PermissionError as e:
        print(f"[X] Ошибка доступа: {e}")
        print(f"   Убедитесь, что у вас есть права на запись в директорию.")
    except Exception as e:
        print(f"[X] Ошибка при создании плейлиста из разницы: {e}")
        traceback.print_exc()
    finally:
        # Всегда завершаем операцию
        stats.end_operation()


def merge_playlists(playlist_path1: str, playlist_path2: str, output_playlist_path: str) -> None:
    """
    Объединяет два XSPF-плейлиста в один, исключая дубликаты по тегу <location>.
    Порядок треков сохраняется: сначала уникальные из первого плейлиста, затем из второго.
    """
    stats.start_operation("Объединение плейлистов")

    try:
        playlist1_paths = read_playlist(playlist_path1)
        playlist2_paths = read_playlist(playlist_path2)

        if not playlist1_paths and not playlist2_paths:
            print("[X] Оба плейлиста пусты или не содержат треков.")
            return

        stats.total_files = len(playlist1_paths) + len(playlist2_paths)

        # dict сохраняет порядок первого появления трека и убирает дубликаты
        decoded_locations = [
            clean_file_path(path_obj.path_to_file)
            for path_obj in playlist1_paths + playlist2_paths
        ]
        unique_locations_list = list(dict.fromkeys(decoded_locations))
        duplicates_count = len(decoded_locations) - len(unique_locations_list)

        output_playlist_path = get_unique_path(output_playlist_path)
        _ensure_parent_dir(output_playlist_path)
        with open(output_playlist_path, 'w', encoding='utf-8') as output_file:
            write_xspf_header(output_file)

            for i, decoded_location in enumerate(unique_locations_list):
                write_xspf_track(output_file, i, _encode_location(decoded_location))

            write_xspf_footer(output_file, len(unique_locations_list))

        print(f"\n{'=' * sc.RESULT_SEPARATOR_WIDTH}")
        print(f"РЕЗУЛЬТАТЫ ОБЪЕДИНЕНИЯ")
        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

        print(f"\nФайлы:")
        print(f"   • {get_filename(playlist_path1)}: {len(playlist1_paths)} треков")
        print(f"   • {get_filename(playlist_path2)}: {len(playlist2_paths)} треков")
        print(f"   • Объединённый плейлист: {len(unique_locations_list)} треков (уникальных)")

        print(f"\n💾 Результаты сохранены:")
        file_size = os.path.getsize(output_playlist_path) if os.path.exists(output_playlist_path) else 0
        print(f"   • Новый плейлист: {output_playlist_path}")
        print(f"   • Размер файла: {file_size:,} байт")

        print(f"{'=' * sc.RESULT_SEPARATOR_WIDTH}")

        stats.found_files = len(unique_locations_list)
        stats.duplicates_found = duplicates_count

    except FileNotFoundError as e:
        print(f"[X] Файл не найден: {e}")
    except PermissionError as e:
        print(f"[X] Ошибка доступа: {e}")
        print(f"   Убедитесь, что у вас есть права на запись в директорию.")
    except Exception as e:
        print(f"[X] Ошибка при объединении плейлистов: {e}")
        traceback.print_exc()
    finally:
        stats.end_operation()
