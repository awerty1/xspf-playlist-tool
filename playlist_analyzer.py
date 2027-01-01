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

import console
import i18n
import styling_constants as sc
from config import get_playlists_edited_dir, get_saved_file_path
from utils import (
    PlaylistPath,
    Statistics,
    clean_file_path,
    find_file_in_directory,
    get_file_path_and_filename_wo_ext,
    get_filename,
    get_location_elements,
    get_unique_path,
    parse_xspf_tree,
    read_playlist,
    save_xspf_tree,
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
                       suffix: str = '', length: int = sc.PROGRESS_BAR_LENGTH, fill: str = '#'):
    """Печатает прогресс-бар."""
    percent = "{0:.1f}".format(100 * (iteration / float(total)))
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    line = f'{prefix} |{bar}| {percent}% {suffix}'
    print('\r' + console.colorize(line, console.Style.SECTION),
          end='\r' if iteration != total else '\n')


def _progress_step(total: int) -> int:
    """Шаг обновления прогресс-бара: не больше PROGRESS_MAX_UPDATES перерисовок."""
    if total <= 0:
        return 1
    return max(1, (total + sc.PROGRESS_MAX_UPDATES - 1) // sc.PROGRESS_MAX_UPDATES)


def _update_progress(index: int, total: int, step: int, prefix_key: str) -> None:
    """Обновляет прогресс-бар с адаптивным шагом и всегда печатает финальное состояние."""
    if total <= 0:
        return
    if (index + 1) % step == 0 or index == total - 1:
        print_progress_bar(index + 1, total,
                           prefix=i18n.t(prefix_key),
                           suffix=f'{index + 1}/{total}')


def analyze_playlist(playlist_path: str) -> None:
    """
    Анализ сломанных путей до файла.
    Создает отчет в broken_links.txt.
    """

    stats.start_operation(i18n.t("analyzer.op.analyze"))

    try:
        playlist_paths = read_playlist(playlist_path)
        stats.total_files = len(playlist_paths)

        if not playlist_paths:
            console.print_error(i18n.t("analyzer.analyze.read_failed", path=playlist_path))
            stats.end_operation()
            return

        playlist_filename = get_filename(playlist_path)

        print("\n" + i18n.t("analyzer.analyze.playlist", name=playlist_filename))
        print(i18n.t("analyzer.analyze.total_to_check", count=stats.total_files))

        # Определяем ширину консоли для форматирования
        try:
            console_width = shutil.get_terminal_size().columns - 10  # Отступы
            console_width = min(console_width, sc.MAX_CONSOLE_WIDTH)  # Максимальная ширина
        except (OSError, ValueError):
            console_width = sc.DEFAULT_CONSOLE_WIDTH_IF_FAILED  # Стандартная ширина по умолчанию

        broken_links = []
        working_links = []

        print("\n" + i18n.t("analyzer.analyze.checking_files"))

        # Проверяем все пути
        progress_step = _progress_step(len(playlist_paths))
        for i, link in enumerate(playlist_paths):
            decoded_path = clean_file_path(link.path_to_file)
            exists = os.path.exists(decoded_path)

            if exists:
                working_links.append(link)
            else:
                broken_links.append(link)

            # Показываем прогресс
            _update_progress(i, len(playlist_paths), progress_step,
                             'analyzer.analyze.progress_prefix')

        stats.broken_links = len(broken_links)
        stats.working_links = len(working_links)

        # Записываем отчет в файл (не перезаписывая существующий)
        report_path = get_unique_path(get_saved_file_path())
        _ensure_parent_dir(report_path)

        with open(report_path, 'w', encoding='utf-8') as output_file:
            # Заголовок отчета
            output_file.write(i18n.t("analyzer.analyze.report_title", name=playlist_filename))
            output_file.write(i18n.t(
                "analyzer.analyze.report_created_at",
                date=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            ))
            output_file.write(i18n.t("analyzer.analyze.report_total", count=stats.total_files))
            output_file.write(i18n.t("analyzer.analyze.report_working", count=stats.working_links))
            output_file.write(i18n.t("analyzer.analyze.report_broken", count=stats.broken_links))
            output_file.write("=" * sc.REPORT_HEADER_WIDTH + "\n\n")

            if broken_links:
                output_file.write(i18n.t("analyzer.analyze.report_broken_section",
                                         count=len(broken_links)))
                output_file.write("\n\n")
                for i, link in enumerate(broken_links, 1):
                    # Декодируем путь для читаемости
                    clean_path = clean_file_path(link.path_to_file)
                    output_file.write(f"{i:3d}. {clean_path}\n")

            if working_links:
                output_file.write(f"\n{'=' * sc.REPORT_HEADER_WIDTH}\n\n")
                output_file.write(i18n.t("analyzer.analyze.report_working_section",
                                         count=len(working_links)))
                output_file.write("\n\n")
                for i, link in enumerate(working_links, 1):
                    clean_path = clean_file_path(link.path_to_file)
                    output_file.write(f"{i:3d}. {clean_path}\n")

        # Вывод результатов в консоль
        console.print_section(
            i18n.t("analyzer.analyze.results", name=playlist_filename),
            width=sc.RESULT_SEPARATOR_WIDTH,
            trailing_blank=False,
        )

        # Отображение сломанных ссылок
        if broken_links:
            console.print_warning(i18n.t("analyzer.analyze.broken_section",
                                         count=len(broken_links)))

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
                print("\n  " + i18n.t("analyzer.analyze.more_links",
                                      count=len(broken_links) - links_to_show))

                # Показываем первые несколько символов остальных ссылок
                for i in range(links_to_show, min(links_to_show + 3, len(broken_links))):
                    clean_path = clean_file_path(broken_links[i].path_to_file)
                    filename = os.path.basename(clean_path)
                    print(f"  {i + 1:2d}. .../{filename}")

                if len(broken_links) > links_to_show + 3:
                    print("  ...")
        else:
            console.print_success(i18n.t("analyzer.analyze.no_broken"))

        # Информация о файле отчета
        print("\n" + i18n.t("analyzer.analyze.report_saved"))
        report_size = os.path.getsize(report_path) if os.path.exists(report_path) else 0
        print(i18n.t("analyzer.analyze.report_file", path=report_path))
        print(i18n.t("analyzer.analyze.report_size", size=report_size))

        # Совет по исправлению
        if broken_links:
            print("\n" + i18n.t("analyzer.analyze.recommendations"))
            print(i18n.t("analyzer.analyze.rec1"))
            print(i18n.t("analyzer.analyze.rec2"))
            print(i18n.t("analyzer.analyze.rec3"))

        print()
        console.print_rule(sc.RESULT_SEPARATOR_WIDTH)
        stats.end_operation()

    except FileNotFoundError as e:
        console.print_error(i18n.t("common.file_not_found", path=e))
        stats.end_operation()
    except PermissionError as e:
        console.print_error(i18n.t("common.access_error", error=e))
        stats.end_operation()
    except Exception as e:
        console.print_error(i18n.t("analyzer.analyze.error", error=e))
        traceback.print_exc()
        stats.end_operation()


def replace_path_simple(playlist_path: str, new_path: str) -> None:
    """
    Простая замена путей до файла.
    Создает новый плейлист с суффиксом _siedited.xspf.
    """

    stats.start_operation(i18n.t("analyzer.op.simple"))

    try:
        # Проверяем существование исходного файла
        if not os.path.exists(playlist_path):
            console.print_error(i18n.t("common.file_not_found", path=playlist_path))
            return

        directory, filename_wo_ext = get_file_path_and_filename_wo_ext(playlist_path)
        output_filename = f"{filename_wo_ext}_siedited.xspf"

        playlists_edited_dir = get_playlists_edited_dir()
        # os.path.join автоматически использует правильный разделитель для ОС
        output_path = get_unique_path(os.path.join(playlists_edited_dir, output_filename))

        # Создаем директорию если её нет
        _ensure_parent_dir(output_path)
        display_output_path = output_path.replace(os.sep, '/')

        print("\n" + i18n.t("analyzer.simple.source_playlist", path=playlist_path))
        print(i18n.t("analyzer.simple.new_path", path=new_path))
        print(i18n.t("analyzer.simple.output_file", path=display_output_path))

        # Читаем XML-дерево: метаданные треков и остальные теги не теряются
        tree = parse_xspf_tree(playlist_path)
        root = tree.getroot()
        locations = get_location_elements(root)
        total_tracks = len(locations)

        if total_tracks == 0:
            console.print_warning(i18n.t("analyzer.no_tracks"))
            return

        print("\n" + i18n.t("analyzer.total_tracks", count=total_tracks))

        # Нормализуем и убираем лишние слэши в конце один раз
        normalized_new_path = new_path.replace('\\', '/').rstrip('/')
        # URL-кодируем путь один раз
        encoded_base_path = urllib.parse.quote(normalized_new_path, safe='/:')

        print("\n" + i18n.t("analyzer.simple.replacing"))

        old_location_texts = []
        working_links = 0
        broken_links = 0
        progress_step = _progress_step(len(locations))
        for i, location_elem in enumerate(locations):
            old_path_raw = location_elem.text or ''
            old_location_texts.append(old_path_raw)

            # Имя файла: декодируем из URL/HTML и заново кодируем для URL
            filename_decoded = os.path.basename(clean_file_path(old_path_raw))
            filename_encoded = urllib.parse.quote(filename_decoded, safe='')

            # Собираем полный URL для нового <location>
            full_url = f"{encoded_base_path}/{filename_encoded}"
            location_elem.text = f"file:///{full_url}"

            # Проверяем, существует ли файл по новому пути
            if os.path.exists(f"{normalized_new_path}/{filename_decoded}"):
                working_links += 1
            else:
                broken_links += 1

            # Обновляем прогресс
            _update_progress(i, len(locations), progress_step,
                             'analyzer.simple.progress_prefix')

        # Сохраняем новый файл
        save_xspf_tree(tree, output_path)

        stats.total_files = len(locations)
        stats.broken_links = broken_links
        stats.working_links = working_links

        # Проверяем, что файл создан
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)

            def print_replacement_examples(old_paths_list, base_path_decoded, base_path_encoded):
                if not old_paths_list:
                    console.print_warning(i18n.t("analyzer.simple.no_examples"))
                    return

                console.print_section(
                    i18n.t("analyzer.simple.replaced_paths"),
                    width=sc.STATS_SEPARATOR_WIDTH,
                    trailing_blank=False,
                )

                # Находим несколько примеров
                sample_matches = old_paths_list[:min(sc.MAX_REPLACEMENT_EXAMPLES, len(old_paths_list))]

                for ex_i, old_path_raw in enumerate(sample_matches, 1):
                    # Сырой путь из плейлиста уже извлечён из XML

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
                    print(i18n.t("analyzer.simple.old_path", path=old_path_decoded))

                    # Новый путь в плейлисте
                    print(i18n.t("analyzer.simple.new_path_in_playlist",
                                 path=new_full_path_encoded))

                    print(i18n.t("analyzer.simple.new_path_decoded",
                                 path=new_full_path_decoded))

            # Вывод результатов
            console.print_section(
                i18n.t("analyzer.results"),
                width=sc.RESULT_SEPARATOR_WIDTH,
                trailing_blank=False,
            )

            console.print_success(i18n.t("analyzer.simple.success"))
            print("\n" + i18n.t("analyzer.simple.processed", count=len(locations)))
            print(i18n.t("analyzer.simple.new_playlist", path=display_output_path))
            print(i18n.t("analyzer.file_size", size=file_size))

            # Примеры замененных путей (первые 3)
            print_replacement_examples(
                old_location_texts,
                normalized_new_path,  # base_path_decoded
                encoded_base_path  # base_path_encoded
            )

            # Информация о кодировании
            print("\n" + i18n.t("analyzer.simple.info"))
            print(i18n.t("analyzer.simple.info_old"))
            print(i18n.t("analyzer.simple.info_new_saved"))
            print(i18n.t("analyzer.simple.info_new_view"))

        else:
            console.print_error(i18n.t("analyzer.simple.file_not_created",
                                       path=display_output_path))
            stats.end_operation()
            return

        stats.end_operation()

    except FileNotFoundError as e:
        console.print_error(i18n.t("common.file_not_found", path=e))
        stats.end_operation()
    except PermissionError as e:
        console.print_error(i18n.t("common.access_error", error=e))
        console.print_note(i18n.t("common.make_sure_write"))
        stats.end_operation()
    except Exception as e:
        console.print_error(i18n.t("analyzer.simple.error", error=e))
        traceback.print_exc()
        stats.end_operation()


def replace_path_smart(playlist_path: str, directory_path: str, not_found_path: str) -> None:
    """
    Умная замена путей до файла.
    Ищет файлы по имени в указанной директории и поддиректориях.
    """
    stats.start_operation(i18n.t("analyzer.op.smart"))

    try:
        directory, filename_wo_ext = get_file_path_and_filename_wo_ext(playlist_path)
        output_filename = f"{filename_wo_ext}_smedited.xspf"

        playlists_edited_dir = get_playlists_edited_dir()
        output_path = get_unique_path(os.path.join(playlists_edited_dir, output_filename))

        tree = parse_xspf_tree(playlist_path)
        root = tree.getroot()
        locations = get_location_elements(root)
        stats.total_files = len(locations)

        found_files = defaultdict(list)
        not_found_files = []
        duplicates_count = 0
        replaced_count = 0

        print("\n" + i18n.t("analyzer.smart.search_dir", path=directory_path))
        print(i18n.t("analyzer.total_tracks", count=stats.total_files))

        progress_step = _progress_step(len(locations))
        for i, location_elem in enumerate(locations):
            file_path = location_elem.text or ''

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
                location_elem.text = f'file:///{new_path}'
            else:
                not_found_files.append(f"{directory_path}/{inner_file_name}")
                stats.not_found_files += 1

            _update_progress(i, len(locations), progress_step,
                             'analyzer.smart.progress_prefix')

        # Новый плейлист сохраняем только если хотя бы один путь реально заменён
        if replaced_count > 0:
            _ensure_parent_dir(output_path)
            save_xspf_tree(tree, output_path)

        # Отчет о ненайденных файлах (не перезаписывая существующий)
        not_found_path = get_unique_path(not_found_path)
        _ensure_parent_dir(not_found_path)
        with open(not_found_path, 'w', encoding='utf-8') as nf_file:
            if not_found_files:
                nf_file.write(i18n.t("analyzer.smart.report_missing",
                                     count=len(not_found_files)))
                for nf_file_path in not_found_files:
                    nf_file.write(f"{nf_file_path}\n")
            else:
                nf_file.write(i18n.t("analyzer.smart.report_none_missing"))

            if duplicates_count > 0:
                nf_file.write(i18n.t("analyzer.smart.report_duplicates",
                                     count=duplicates_count))
                for file_name, paths in found_files.items():
                    if len(paths) > 1:
                        nf_file.write(i18n.t("analyzer.smart.report_file_found",
                                             name=file_name))
                        for path in paths:
                            nf_file.write(f"  {path}\n")

        # Улучшенный вывод результатов
        console.print_section(
            i18n.t("analyzer.smart.results"),
            width=sc.RESULT_SEPARATOR_WIDTH,
            trailing_blank=False,
        )

        if not_found_files:
            console.print_warning(i18n.t("analyzer.smart.not_found_section",
                                         count=len(not_found_files)))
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
                print("  " + i18n.t(
                    "analyzer.smart.more_files",
                    count=len(not_found_files) - sc.MAX_NOT_FOUND_FILES_TO_SHOW,
                ))

        if replaced_count == 0:
            console.print_warning(i18n.t("analyzer.smart.nothing_found"))

        print("\n" + i18n.t("analyzer.smart.results_saved"))
        if replaced_count > 0:
            print(i18n.t("analyzer.smart.new_playlist", path=output_path))
            print(i18n.t("analyzer.smart.replaced_count",
                         count=replaced_count, total=stats.total_files))
        else:
            print(i18n.t("analyzer.smart.no_new_playlist"))
        print(i18n.t("analyzer.smart.report_path", path=not_found_path))
        print()
        console.print_rule(sc.RESULT_SEPARATOR_WIDTH)

        stats.duplicates_found = duplicates_count
        stats.end_operation()

    except FileNotFoundError as e:
        console.print_error(i18n.t("common.file_not_found", path=e))
        stats.end_operation()
    except PermissionError as e:
        console.print_error(i18n.t("common.access_error", error=e))
        console.print_note(i18n.t("common.make_sure_read_write"))
        stats.end_operation()
    except Exception as e:
        console.print_error(i18n.t("analyzer.smart.error", error=e))
        traceback.print_exc()
        stats.end_operation()


def checkin_xspf_diff(playlist_path1: str, playlist_path2: str, diff_output_path: str) -> dict:
    """
    Сравнивает два XSPF-плейлиста по нормализованным путям.
    Пишет текстовый отчёт и JSON-манифест рядом с ним (для create_new_file_with_diff).
    Возвращает словарь с результатом сравнения.
    """
    stats.start_operation(i18n.t("analyzer.op.diff"))
    result = {"only_in_first": [], "only_in_second": [], "all_diffs": [], "common": 0}

    try:
        playlist1 = read_playlist(playlist_path1)
        playlist2 = read_playlist(playlist_path2)

        if not playlist1 or not playlist2:
            console.print_error(i18n.t("analyzer.diff.read_error"))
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
            diff_file.write(i18n.t("analyzer.diff.report_title",
                                   p1=playlist1_filename, p2=playlist2_filename))

            if not all_diffs:
                diff_file.write(i18n.t("analyzer.diff.identical"))
            else:
                if only_in_first:
                    diff_file.write(i18n.t("analyzer.diff.unique_in",
                                           name=playlist1_filename,
                                           count=len(only_in_first)))
                    for i, path in enumerate(only_in_first, 1):
                        diff_file.write(f"{i}. {path}\n")
                    diff_file.write("\n")
                if only_in_second:
                    diff_file.write(i18n.t("analyzer.diff.unique_in",
                                           name=playlist2_filename,
                                           count=len(only_in_second)))
                    for i, path in enumerate(only_in_second, 1):
                        diff_file.write(f"{i}. {path}\n")
                    diff_file.write("\n")

            diff_file.write(i18n.t("analyzer.diff.report_stats_title"))
            diff_file.write(i18n.t("analyzer.diff.report_total_diffs", count=len(all_diffs)))
            diff_file.write(i18n.t("analyzer.diff.report_unique_count",
                                   name=playlist2_filename, count=len(only_in_second)))
            diff_file.write(i18n.t("analyzer.diff.report_unique_count",
                                   name=playlist1_filename, count=len(only_in_first)))
            diff_file.write(i18n.t("analyzer.diff.report_common", count=common))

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

        console.print_section(
            i18n.t("analyzer.diff.results"),
            width=sc.RESULT_SEPARATOR_WIDTH,
            trailing_blank=False,
        )

        print("\n" + i18n.t("analyzer.diff.files"))
        print(i18n.t("analyzer.diff.file_tracks", name=playlist1_filename,
                     count=len(playlist1)))
        print(i18n.t("analyzer.diff.file_tracks", name=playlist2_filename,
                     count=len(playlist2)))

        print("\n" + i18n.t("analyzer.diff.stats_title"))
        print(i18n.t("analyzer.diff.common_tracks", count=common))
        print(i18n.t("analyzer.diff.unique_tracks", name=playlist1_filename,
                     count=len(only_in_first)))
        print(i18n.t("analyzer.diff.unique_tracks", name=playlist2_filename,
                     count=len(only_in_second)))
        print(i18n.t("analyzer.diff.total_diffs", count=len(all_diffs)))

        if only_in_first:
            print("\n" + i18n.t("analyzer.diff.unique_in_heading",
                               name=playlist1_filename))
            for i, path in enumerate(only_in_first[:5], 1):
                print(f"   {i}. {os.path.basename(path)}")
            if len(only_in_first) > 5:
                print(i18n.t("analyzer.diff.more_tracks",
                             count=len(only_in_first) - 5))

        if only_in_second:
            print("\n" + i18n.t("analyzer.diff.unique_in_heading",
                               name=playlist2_filename))
            for i, path in enumerate(only_in_second[:5], 1):
                print(f"   {i}. {os.path.basename(path)}")
            if len(only_in_second) > 5:
                print(i18n.t("analyzer.diff.more_tracks",
                             count=len(only_in_second) - 5))

        print("\n" + i18n.t("analyzer.diff.report_saved", path=diff_output_path))
        print(i18n.t("analyzer.diff.manifest_saved", path=manifest_path))
        print()
        console.print_rule(sc.RESULT_SEPARATOR_WIDTH)
        return result

    except FileNotFoundError as e:
        console.print_error(i18n.t("common.file_not_found", path=e))
        return result
    except PermissionError as e:
        console.print_error(i18n.t("common.access_error", error=e))
        return result
    except Exception as e:
        console.print_error(i18n.t("analyzer.diff.error", error=e))
        traceback.print_exc()
        return result
    finally:
        stats.end_operation()


def create_new_file_with_diff(diff_file_path: str, output_playlist_path: str) -> None:
    """
    Создание нового XSPF файла с треками из различий.
    Читает JSON-манифест, созданный checkin_xspf_diff рядом с текстовым отчётом.
    """
    stats.start_operation(i18n.t("analyzer.op.from_diff"))

    try:
        manifest_path = _find_latest_diff_manifest(diff_file_path)
        if manifest_path is None:
            if not os.path.exists(diff_file_path):
                console.print_error(i18n.t("common.file_not_found", path=diff_file_path))
            else:
                console.print_error(i18n.t("analyzer.from_diff.manifest_not_found",
                                           path=get_diff_manifest_path(diff_file_path)))
            console.print_note(i18n.t("analyzer.from_diff.run_diff_first"))
            return

        try:
            with open(manifest_path, 'r', encoding='utf-8') as manifest_file:
                manifest = json.load(manifest_file)
        except (OSError, json.JSONDecodeError) as e:
            console.print_error(i18n.t("analyzer.from_diff.manifest_read_error", error=e))
            return

        file_paths = [
            p for p in manifest.get("all_diffs", [])
            if isinstance(p, str) and p.strip()
        ]
        stats.total_files = len(file_paths)

        if not file_paths:
            console.print_warning(i18n.t("analyzer.from_diff.no_paths"))
            console.print_note(i18n.t("analyzer.from_diff.identical_or_empty",
                                      path=manifest_path))
            return

        print(i18n.t("analyzer.from_diff.creating", count=len(file_paths)))

        output_playlist_path = get_unique_path(output_playlist_path)
        _ensure_parent_dir(output_playlist_path)
        with open(output_playlist_path, 'w', encoding='utf-8') as xspf_file:
            write_xspf_header(xspf_file)

            progress_step = _progress_step(len(file_paths))
            for i, file_path in enumerate(file_paths):
                write_xspf_track(xspf_file, i, _encode_location(file_path))
                _update_progress(i, len(file_paths), progress_step,
                                 'analyzer.from_diff.progress_prefix')

            write_xspf_footer(xspf_file, len(file_paths))

        if os.path.exists(output_playlist_path):
            file_size = os.path.getsize(output_playlist_path)

            print()
            console.print_rule(sc.RESULT_SEPARATOR_WIDTH)
            console.print_success(i18n.t("analyzer.from_diff.success"))
            console.print_rule(sc.RESULT_SEPARATOR_WIDTH)

            print("\n" + i18n.t("analyzer.from_diff.stats"))
            print(i18n.t("analyzer.from_diff.tracks_created", count=len(file_paths)))
            print(i18n.t("analyzer.file_size", size=file_size))
            print(i18n.t("analyzer.from_diff.file_path", path=output_playlist_path))

            print("\n" + i18n.t("analyzer.from_diff.first_tracks"))
            for i, path in enumerate(file_paths[:sc.NUMBER_OF_TRACKS_TO_SHOW], 1):
                print(f"   {i}. {os.path.basename(path)}")

            if len(file_paths) > sc.NUMBER_OF_TRACKS_TO_SHOW:
                print(i18n.t("analyzer.from_diff.more_tracks",
                             count=len(file_paths) - sc.NUMBER_OF_TRACKS_TO_SHOW))

            print()
            console.print_rule(sc.RESULT_SEPARATOR_WIDTH)
        else:
            console.print_error(i18n.t("analyzer.from_diff.file_not_created",
                                       path=output_playlist_path))

    except PermissionError as e:
        console.print_error(i18n.t("common.access_error", error=e))
        console.print_note(i18n.t("common.make_sure_write_dir"))
    except Exception as e:
        console.print_error(i18n.t("analyzer.from_diff.error", error=e))
        traceback.print_exc()
    finally:
        # Всегда завершаем операцию
        stats.end_operation()


def merge_playlists(playlist_path1: str, playlist_path2: str, output_playlist_path: str) -> None:
    """
    Объединяет два XSPF-плейлиста в один, исключая дубликаты по тегу <location>.
    Порядок треков сохраняется: сначала уникальные из первого плейлиста, затем из второго.
    """
    stats.start_operation(i18n.t("analyzer.op.merge"))

    try:
        playlist1_paths = read_playlist(playlist_path1)
        playlist2_paths = read_playlist(playlist_path2)

        if not playlist1_paths and not playlist2_paths:
            console.print_error(i18n.t("analyzer.merge.empty"))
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

            progress_step = _progress_step(len(unique_locations_list))
            for i, decoded_location in enumerate(unique_locations_list):
                write_xspf_track(output_file, i, _encode_location(decoded_location))
                _update_progress(i, len(unique_locations_list), progress_step,
                                 'analyzer.merge.progress_prefix')

            write_xspf_footer(output_file, len(unique_locations_list))

        console.print_section(
            i18n.t("analyzer.merge.results"),
            width=sc.RESULT_SEPARATOR_WIDTH,
            trailing_blank=False,
        )

        print("\n" + i18n.t("analyzer.merge.files"))
        print(i18n.t("analyzer.diff.file_tracks", name=get_filename(playlist_path1),
                     count=len(playlist1_paths)))
        print(i18n.t("analyzer.diff.file_tracks", name=get_filename(playlist_path2),
                     count=len(playlist2_paths)))
        print(i18n.t("analyzer.merge.merged_playlist", count=len(unique_locations_list)))

        print("\n" + i18n.t("analyzer.merge.results_saved"))
        file_size = os.path.getsize(output_playlist_path) if os.path.exists(output_playlist_path) else 0
        print(i18n.t("analyzer.merge.new_playlist", path=output_playlist_path))
        print(i18n.t("analyzer.file_size", size=file_size))

        print()
        console.print_rule(sc.RESULT_SEPARATOR_WIDTH)

        stats.found_files = len(unique_locations_list)
        stats.duplicates_found = duplicates_count

    except FileNotFoundError as e:
        console.print_error(i18n.t("common.file_not_found", path=e))
    except PermissionError as e:
        console.print_error(i18n.t("common.access_error", error=e))
        console.print_note(i18n.t("common.make_sure_write_dir"))
    except Exception as e:
        console.print_error(i18n.t("analyzer.merge.error", error=e))
        traceback.print_exc()
    finally:
        stats.end_operation()
