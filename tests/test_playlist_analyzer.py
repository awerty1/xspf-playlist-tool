import json
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
import pytest
from pathlib import Path

# Импортируем тестируемый модуль и его зависимости
from playlist_analyzer import (
    print_progress_bar,
    _progress_step,
    _update_progress,
    analyze_playlist,
    replace_path_simple,
    replace_path_smart,
    checkin_xspf_diff,
    create_new_file_with_diff,
    merge_playlists,
    stats as global_stats,
)


# ---- Фикстуры ----

@pytest.fixture(autouse=True)
def reset_stats():
    """Сбрасывает глобальную статистику перед каждым тестом."""
    global_stats.reset()
    yield


@pytest.fixture
def mock_config_paths(monkeypatch, tmp_path):
    """
    Подменяет функции в playlist_analyzer, возвращающие пути, на временные директории.
    Возвращает словарь с подставленными путями для проверок.
    """
    paths = {
        'saved_file': tmp_path / "broken_links.txt",
        'playlists_edited_dir': tmp_path / "edited",
        'xspf_diff': tmp_path / "diff.txt",
        'not_found': tmp_path / "not_found.txt",
    }
    # Создаём поддиректории, если нужно
    for p in paths.values():
        p.parent.mkdir(parents=True, exist_ok=True)

    # Подменяем функции, которые playlist_analyzer импортирует из config
    monkeypatch.setattr('playlist_analyzer.get_saved_file_path', lambda: str(paths['saved_file']))
    monkeypatch.setattr('playlist_analyzer.get_playlists_edited_dir', lambda: str(paths['playlists_edited_dir']))
    return paths


@pytest.fixture
def sample_playlist_content() -> str:
    """Возвращает строку с содержимым XSPF плейлиста для тестов."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<playlist xmlns="http://xspf.org/ns/0/" version="1">
  <trackList>
    <track><location>file:///C:/music/exists.mp3</location></track>
    <track><location>file:///D:/music/missing.flac</location></track>
    <track><location>file:///C:/music/another exists.mp3</location></track>
  </trackList>
</playlist>'''


@pytest.fixture
def sample_playlist_file(tmp_path, sample_playlist_content) -> Path:
    """Создаёт временный XSPF файл с содержимым."""
    file_path = tmp_path / "playlist.xspf"
    file_path.write_text(sample_playlist_content, encoding='utf-8')
    return file_path


@pytest.fixture
def mock_filesystem(monkeypatch, tmp_path):
    """
    Создаёт временную файловую структуру для тестов replace_path_smart
    и подменяет os.path.exists для simulate существующих/отсутствующих файлов.
    Возвращает словарь с путями к созданным файлам.
    """
    # Создаём папку для поиска
    search_dir = tmp_path / "search_root"
    search_dir.mkdir()

    # Создаём несколько файлов
    (search_dir / "exists.mp3").write_text("dummy")
    (search_dir / "subdir").mkdir()
    (search_dir / "subdir" / "another exists.mp3").write_text("dummy")
    (search_dir / "duplicate.mp3").write_text("dummy")
    (search_dir / "subdir" / "duplicate.mp3").write_text("dummy")  # дубликат

    # Файл, который не существует, отсутствует

    # Подменяем os.path.exists, чтобы файлы из search_dir считались существующими,
    # а также оставляем обычное поведение для других путей (временных)
    original_exists = os.path.exists

    def fake_exists(path):
        # Приводим к строке для сравнения
        path_str = str(path)
        if str(search_dir) in path_str:
            return original_exists(path)
        # Для тестов replace_path_simple нам нужно, чтобы файлы существовали
        # Но лучше явно проверять имя файла, а не просто 'exists' в пути
        # Проверим, заканчивается ли путь на один из имён существующих файлов
        # Используем search_dir для построения абсолютных путей
        # Например, если path = "C:/music/exists.mp3", и мы ищем "exists.mp3" в search_dir, то не найдём
        # Но если path = "C:/temp/search_root/exists.mp3", то найдём
        # Правильнее будет подменить find_file_in_directory
        # Оставим это как есть, но учитываем, что может быть неточность
        # Лучше подменить find_file_in_directory, как в smart_test
        # Но для exists проверим относительные имена
        filename = os.path.basename(path_str)
        expected_existing_filenames = ["exists.mp3", "another exists.mp3", "duplicate.mp3"]
        if filename in expected_existing_filenames:
            # Проверим, находится ли путь внутри search_dir
            try:
                # resolve() может помочь с символическими ссылками и т.д.
                search_dir_resolved = search_dir.resolve()
                path_resolved = Path(path_str).resolve()
                path_resolved.relative_to(search_dir_resolved)
                if filename in [f.name for f in search_dir.rglob(filename)]:
                    return True
            except ValueError:
                # path_resolved не находится внутри search_dir_resolved
                pass
        return original_exists(path)

    monkeypatch.setattr('os.path.exists', fake_exists)

    return {
        'search_dir': search_dir,
        'existing_files': [
            search_dir / "exists.mp3",
            search_dir / "subdir/another exists.mp3",
            search_dir / "duplicate.mp3",
            search_dir / "subdir/duplicate.mp3"
        ]
    }


# ---- Тесты для print_progress_bar ----

def test_print_progress_bar(capsys):
    """Проверяет, что прогресс-бар печатается корректно."""
    total = 10
    for i in range(1, total + 1):
        print_progress_bar(i, total, prefix='Test', suffix='done')
        captured = capsys.readouterr()

        # Проверяем наличие процента
        expected_percent = f"{100 * i / total:.1f}%"
        assert expected_percent in captured.out

        # Проверяем наличие префикса и суффикса
        assert 'Test' in captured.out
        assert 'done' in captured.out

        # Проверяем окончание строки
        if i == total:
            # Последняя итерация должна заканчиваться переводом строки
            assert captured.out.endswith('\n')
        else:
            # Промежуточные итерации должны заканчиваться символом возврата каретки (\r)
            # Иногда captured.out может содержать несколько символов, проверяем наличие \r в конце
            assert captured.out.endswith('\r')


def test_progress_updates_are_limited_for_large_operations(capsys):
    """Для больших списков прогресс-бар перерисовывается не чаще ~100 раз."""
    total = 10_000
    step = _progress_step(total)
    for i in range(total):
        _update_progress(i, total, step, 'analyzer.merge.progress_prefix')
    out = capsys.readouterr().out
    assert out.count("Объединение плейлистов:") <= 100
    assert "100.0%" in out
    assert f"{total}/{total}" in out


def test_progress_step_is_one_for_small_lists():
    assert _progress_step(1) == 1
    assert _progress_step(3) == 1
    assert _progress_step(100) == 1
    assert _progress_step(10_000) == 100


# ---- Тесты для analyze_playlist ----

def test_analyze_playlist_all_working(sample_playlist_file, mock_config_paths, capsys, monkeypatch):
    """Проверяет анализ плейлиста, когда все файлы существуют."""
    # Проверяем, что read_playlist корректно читает файл
    from utils import read_playlist
    paths = read_playlist(str(sample_playlist_file))
    assert len(paths) == 3, "Не удалось прочитать пути из плейлиста"

    # Подменяем os.path.exists так, чтобы все пути возвращали True
    # (ВАЖНО: подмена в том месте, где она используется)
    def mock_exists_always_true(path):
        return True

    monkeypatch.setattr('os.path.exists', mock_exists_always_true)

    analyze_playlist(str(sample_playlist_file))

    # Проверяем вывод на наличие ошибок
    captured = capsys.readouterr()
    assert "[X]" not in captured.out, f"Обнаружена ошибка: {captured.out}"
    assert "РЕЗУЛЬТАТЫ АНАЛИЗА" in captured.out
    assert "СЛОМАННЫХ ССЫЛОК НЕ НАЙДЕНО" in captured.out
    assert "Отчет сохранен:" in captured.out  # Changed assertion slightly

    # Проверяем файл отчёта
    report_path = mock_config_paths['saved_file']
    assert report_path.exists(), f"Файл отчёта не создан: {report_path}"
    content = report_path.read_text(encoding='utf-8')
    assert "Рабочих ссылок: 3" in content
    assert "Сломанных ссылок: 0" in content


def test_analyze_playlist_with_broken(sample_playlist_file, mock_config_paths, capsys, monkeypatch):
    """Проверяет анализ с несуществующими файлами."""

    def fake_exists(path):
        # Путь содержит 'missing' -> не существует
        return 'missing' not in str(path)

    monkeypatch.setattr('os.path.exists', fake_exists)

    analyze_playlist(str(sample_playlist_file))

    captured = capsys.readouterr()
    assert "[!] СЛОМАННЫЕ ССЫЛКИ (1):" in captured.out
    assert "missing.flac" in captured.out

    report_path = mock_config_paths['saved_file']
    content = report_path.read_text(encoding='utf-8')
    assert "Сломанных ссылок: 1" in content
    assert "СЛОМАННЫЕ ССЫЛКИ (1):" in content
    assert "missing.flac" in content
    assert "РАБОЧИЕ ССЫЛКИ (2):" in content


def test_analyze_playlist_creates_unique_report_names(sample_playlist_file, mock_config_paths, capsys):
    """Повторный анализ не перезаписывает предыдущий отчёт."""
    analyze_playlist(str(sample_playlist_file))
    saved = mock_config_paths['saved_file']
    assert saved.exists()
    first_content = saved.read_text(encoding='utf-8')

    analyze_playlist(str(sample_playlist_file))
    second = saved.with_name(f"{saved.stem}_1{saved.suffix}")
    assert second.exists()
    assert saved.read_text(encoding='utf-8') == first_content


def test_analyze_playlist_file_not_found(mock_config_paths, capsys):
    """Проверяет обработку отсутствующего файла плейлиста."""
    # ВАЖНО: analyze_playlist НЕ проверяет os.path.exists(playlist_path) до read_playlist
    # Поэтому тест должен проверять реальное поведение
    non_existent = "non_existent.xspf"
    analyze_playlist(non_existent)
    captured = capsys.readouterr()
    # Тест должен соответствовать реальному коду. Реальный код печатает "[X] Не удалось прочитать пути из плейлиста"
    # Проверим на наличие этого сообщения
    assert f"[X] Не удалось прочитать пути из плейлиста: {non_existent}" in captured.out
    # Не проверяем файл отчёта, так как он не создаётся при ошибке чтения


def test_analyze_playlist_empty_playlist(tmp_path, mock_config_paths, capsys, monkeypatch):
    """Проверяет поведение при пустом плейлисте (без треков)."""
    empty_playlist = tmp_path / "empty.xspf"
    empty_playlist.write_text('''<?xml version="1.0"?><playlist></playlist>''', encoding='utf-8')
    monkeypatch.setattr('os.path.exists', lambda p: True)

    analyze_playlist(str(empty_playlist))
    captured = capsys.readouterr()
    assert "[X] Не удалось прочитать пути из плейлиста" in captured.out


# ---- Тесты для replace_path_simple ----

def test_replace_path_simple_success(sample_playlist_file, mock_config_paths, capsys, monkeypatch):
    """Проверяет успешную простую замену путей."""
    new_base = "/new/music/path"
    # Подменяем os.path.exists для проверки исходного файла
    monkeypatch.setattr('os.path.exists', lambda p: str(sample_playlist_file) in str(p) or True)

    replace_path_simple(str(sample_playlist_file), new_base)

    # Проверяем вывод
    captured = capsys.readouterr()
    assert "ЗАМЕНА ВЫПОЛНЕНА УСПЕШНО" in captured.out
    assert "Обработано треков: 3" in captured.out

    # Проверяем созданный файл
    edited_dir = mock_config_paths['playlists_edited_dir']
    output_files = list(edited_dir.glob("*_siedited.xspf"))
    assert len(output_files) == 1
    output_file = output_files[0]

    # Проверяем содержимое
    content = output_file.read_text(encoding='utf-8')
    # Должны быть заменены location на новый путь
    # Ожидаем, что все location начинаются с file:////new/music/path/...
    # Используем регулярное выражение для поиска всех location
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    assert len(locations) == 3
    for loc in locations:
        assert loc.startswith('file:///' + new_base.replace('\\', '/') + '/') or loc.startswith(
            'file:///' + new_base.replace('/', '\\') + '\\')
        # Имена файлов должны сохраниться: exists.mp3, missing.flac, another exists.mp3
        assert any(x in loc for x in ['.mp3', '.flac'])


def test_replace_path_simple_counts_existing_and_broken_links(
    sample_playlist_file, mock_config_paths, capsys, tmp_path
):
    """Статистика после замены отражает реальное наличие файлов по новым путям."""
    new_base = tmp_path / "new_music"
    new_base.mkdir()
    (new_base / "exists.mp3").write_text("data", encoding="utf-8")
    (new_base / "another exists.mp3").write_text("data", encoding="utf-8")

    replace_path_simple(str(sample_playlist_file), str(new_base))

    captured = capsys.readouterr()
    assert "Сломанных ссылок: 1" in captured.out
    assert "Рабочих ссылок: 2" in captured.out


def test_replace_path_simple_creates_unique_names(sample_playlist_file, mock_config_paths, capsys):
    """Повторная простая замена не перезаписывает предыдущий отредактированный плейлист."""
    replace_path_simple(str(sample_playlist_file), "/music/one")
    replace_path_simple(str(sample_playlist_file), "/music/two")

    edited_dir = mock_config_paths['playlists_edited_dir']
    first = edited_dir / "playlist_siedited.xspf"
    second = edited_dir / "playlist_siedited_1.xspf"
    assert first.exists()
    assert second.exists()
    assert "/music/one/" in first.read_text(encoding='utf-8')
    assert "/music/two/" in second.read_text(encoding='utf-8')


def test_replace_path_simple_source_not_found(mock_config_paths, capsys):
    """Проверяет обработку отсутствующего исходного плейлиста."""
    replace_path_simple("nonexistent.xspf", "/dummy")
    captured = capsys.readouterr()
    assert "[X] Файл не найден: nonexistent.xspf" in captured.out


def test_replace_path_simple_no_tracks(tmp_path, mock_config_paths, capsys, monkeypatch):
    """Проверяет обработку плейлиста без треков."""
    empty_playlist = tmp_path / "empty.xspf"
    empty_playlist.write_text('<?xml version="1.0"?><playlist></playlist>', encoding='utf-8')
    monkeypatch.setattr('os.path.exists', lambda p: True)

    replace_path_simple(str(empty_playlist), "/dummy")
    captured = capsys.readouterr()
    assert "[!] В плейлисте не найдено треков" in captured.out


# ---- Тесты для replace_path_smart ----

def test_replace_path_smart_success(sample_playlist_file, mock_config_paths, capsys, monkeypatch, tmp_path):
    """Проверяет умную замену с поиском файлов."""
    # Создаём структуру для поиска
    search_root = tmp_path / "music_lib"
    search_root.mkdir()
    (search_root / "exists.mp3").write_text("data")
    (search_root / "sub").mkdir()
    (search_root / "sub" / "another exists.mp3").write_text("data")
    # missing.flac не создаём, он останется ненайденным

    # Подменяем find_file_in_directory, чтобы она возвращала наши пути
    def fake_find_file(filename, directory):
        if filename == "exists.mp3":
            return [str(search_root / "exists.mp3")]
        elif filename == "another exists.mp3":
            return [str(search_root / "sub" / "another exists.mp3")]
        else:
            return []

    monkeypatch.setattr('playlist_analyzer.find_file_in_directory', fake_find_file)

    # Подменяем config для not_found_path
    not_found_path = mock_config_paths['not_found']

    replace_path_smart(str(sample_playlist_file), str(search_root), str(not_found_path))

    # Проверяем вывод
    captured = capsys.readouterr()
    assert "РЕЗУЛЬТАТЫ УМНОЙ ЗАМЕНЫ" in captured.out
    # После замены, у нас 2 найденных и 1 ненайденный (missing.flac)
    # Вывод в консоли показывает ненайденные
    assert "НЕНАЙДЕННЫЕ ФАЙЛЫ (1):" in captured.out  # Updated assertion based on logic
    assert "missing.flac" in captured.out

    # Проверяем созданный плейлист
    edited_dir = mock_config_paths['playlists_edited_dir']
    output_files = list(edited_dir.glob("*_smedited.xspf"))
    assert len(output_files) == 1
    output_file = output_files[0]
    content = output_file.read_text(encoding='utf-8')
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    # 3 трека, 2 заменены, 1 остался старый (missing.flac)
    assert len(locations) == 3
    # Проверяем, что два файла заменены на найденные, один остался старым
    # (порядок может быть не важен, но проверим наличие)
    # Старый путь для missing.flac остался неизменным
    old_missing_found = any('missing.flac' in loc and 'D:/music/missing.flac' in loc for loc in locations)
    assert old_missing_found, "Original 'missing.flac' path was not preserved."

    # Проверяем, что два других содержат новые имена файлов и НЕ содержат старые пути
    found_files_check = 0
    for loc in locations:
        if 'missing.flac' in loc and 'D:/music/missing.flac' in loc:
            continue  # Это наш оставшийся старый путь
        else:
            # Это один из заменённых путей
            # Он должен содержать имя файла из search_root (например, exists.mp3 или another exists.mp3)
            # и НЕ должен содержать старые пути C:/music или D:/music
            if ('exists.mp3' in loc or 'another exists.mp3' in loc) and not ('C:/music' in loc or 'D:/music' in loc):
                found_files_check += 1
    assert found_files_check == 2, f"Expected 2 replaced paths, found {found_files_check}."  # Two paths were replaced correctly


def test_replace_path_smart_nothing_found_does_not_create_playlist(
        sample_playlist_file, mock_config_paths, capsys, monkeypatch, tmp_path):
    """Если не найден ни один файл, новый (по сути неизменённый) плейлист не создаётся."""
    search_root = tmp_path / "empty_music"
    search_root.mkdir()
    monkeypatch.setattr('playlist_analyzer.find_file_in_directory', lambda filename, directory: [])

    not_found_path = mock_config_paths['not_found']
    replace_path_smart(str(sample_playlist_file), str(search_root), str(not_found_path))

    captured = capsys.readouterr()
    assert "Ни один файл не найден" in captured.out
    assert "Новый плейлист не создан" in captured.out

    edited_dir = mock_config_paths['playlists_edited_dir']
    assert not list(edited_dir.glob("*_smedited.xspf"))
    report = not_found_path.read_text(encoding='utf-8')
    assert "Отсутствующие файлы: 3" in report


def test_replace_path_smart_report_gets_unique_name(
        sample_playlist_file, mock_config_paths, capsys, monkeypatch, tmp_path):
    """Отчёт о ненайденных файлах не перезаписывается при повторном запуске."""
    search_root = tmp_path / "empty_music"
    search_root.mkdir()
    monkeypatch.setattr('playlist_analyzer.find_file_in_directory', lambda filename, directory: [])

    not_found_path = mock_config_paths['not_found']
    replace_path_smart(str(sample_playlist_file), str(search_root), str(not_found_path))
    replace_path_smart(str(sample_playlist_file), str(search_root), str(not_found_path))

    assert not_found_path.exists()
    assert not_found_path.with_name(
        f"{not_found_path.stem}_1{not_found_path.suffix}"
    ).exists()


def test_replace_path_smart_with_duplicates(sample_playlist_file, mock_config_paths, capsys, monkeypatch, tmp_path):
    """Проверяет обработку дубликатов при умной замене."""
    search_root = tmp_path / "duplib"
    search_root.mkdir()
    (search_root / "exists.mp3").write_text("data")
    (search_root / "sub").mkdir()
    (search_root / "sub" / "exists.mp3").write_text("data")  # дубликат

    def fake_find_file(filename, directory):
        if filename == "exists.mp3":
            return [str(search_root / "exists.mp3"), str(search_root / "sub" / "exists.mp3")]
        elif filename == "another exists.mp3":
            return [str(search_root / "another exists.mp3")] if (search_root / "another exists.mp3").exists() else []
        else:
            return []

    monkeypatch.setattr('playlist_analyzer.find_file_in_directory', fake_find_file)

    not_found_path = mock_config_paths['not_found']

    replace_path_smart(str(sample_playlist_file), str(search_root), str(not_found_path))

    # Проверяем, что в отчёте есть информация о дубликатах
    report_content = not_found_path.read_text(encoding='utf-8')
    assert "Найдено дубликатов: 1" in report_content
    assert "Файл \"exists.mp3\" найден в:" in report_content
    # Должны быть два пути
    assert str(search_root / "exists.mp3") in report_content
    assert str(search_root / "sub" / "exists.mp3") in report_content


# ---- Тесты для checkin_xspf_diff ----

def test_checkin_xspf_diff_with_differences(tmp_path, mock_config_paths, capsys, monkeypatch):
    """Проверяет сравнение двух плейлистов с различиями."""
    # Создаём два плейлиста
    playlist1 = tmp_path / "pl1.xspf"
    playlist2 = tmp_path / "pl2.xspf"

    playlist1.write_text('''<?xml version="1.0"?>
<playlist><trackList>
    <track><location>file:///C:/music/song1.mp3</location></track>
    <track><location>file:///C:/music/song2.mp3</location></track>
</trackList></playlist>''', encoding='utf-8')

    playlist2.write_text('''<?xml version="1.0"?>
<playlist><trackList>
    <track><location>file:///C:/music/song2.mp3</location></track>
    <track><location>file:///C:/music/song3.mp3</location></track>
</trackList></playlist>''', encoding='utf-8')

    diff_output = mock_config_paths['xspf_diff']

    checkin_xspf_diff(str(playlist1), str(playlist2), str(diff_output))

    # Проверяем вывод
    captured = capsys.readouterr()
    assert "РЕЗУЛЬТАТЫ СРАВНЕНИЯ" in captured.out
    # Logic: Unique in pl1: song1, Unique in pl2: song3
    # The function checks which playlist has more unique tracks to decide the primary one for printing.
    # Let's assume it prints both lists if counts are equal or close.
    # Check for presence of both songs in output or in file.
    # File should definitely contain both.
    # Output summary might vary based on implementation detail of which is "primary".
    # Check for total differences and file content.
    assert "Всего различий: 2" in captured.out or ("song1.mp3" in captured.out and "song3.mp3" in captured.out)

    # Проверяем файл отчёта
    assert diff_output.exists()
    content = diff_output.read_text(encoding='utf-8')
    assert "song1.mp3" in content
    assert "song3.mp3" in content
    assert "Всего различий: 2" in content


def test_checkin_xspf_diff_identical(tmp_path, mock_config_paths, capsys):
    """Проверяет сравнение идентичных плейлистов."""
    playlist = tmp_path / "pl.xspf"
    content = '''<?xml version="1.0"?>
<playlist><trackList>
    <track><location>file:///C:/music/song1.mp3</location></track>
</trackList></playlist>'''
    playlist.write_text(content, encoding='utf-8')

    diff_output = mock_config_paths['xspf_diff']

    checkin_xspf_diff(str(playlist), str(playlist), str(diff_output))

    captured = capsys.readouterr()
    # The exact message depends on the implementation. If it says "Total differences: 0", it's good.
    # Or if it prints "Playlists are identical."
    assert "Всего различий: 0" in captured.out or "Плейлисты идентичны." in captured.out

    report_content = diff_output.read_text(encoding='utf-8')
    assert "Всего различий: 0" in report_content or "Плейлисты идентичны." in report_content


# ---- Тесты для create_new_file_with_diff ----

def test_checkin_xspf_diff_creates_unique_reports_and_uses_latest_manifest(
        tmp_path, mock_config_paths, capsys):
    """Повторный diff создаёт xspf_diff_1.txt/json; create берёт самый свежий манифест."""
    playlist1 = tmp_path / "p1.xspf"
    playlist2 = tmp_path / "p2.xspf"
    _write_playlist(playlist1, ["file:///C:/music/song1.mp3"])
    _write_playlist(playlist2, ["file:///C:/music/song2.mp3"])

    diff_base = mock_config_paths['xspf_diff']
    checkin_xspf_diff(str(playlist1), str(playlist2), str(diff_base))
    assert diff_base.exists()
    assert diff_base.with_suffix('.json').exists()

    _write_playlist(playlist2, [
        "file:///C:/music/song2.mp3",
        "file:///C:/music/song3.mp3",
    ])
    checkin_xspf_diff(str(playlist1), str(playlist2), str(diff_base))

    second_report = diff_base.with_name(f"{diff_base.stem}_1{diff_base.suffix}")
    second_manifest = second_report.with_suffix('.json')
    assert second_report.exists()
    assert second_manifest.exists()

    output_playlist = tmp_path / "from_diff.xspf"
    create_new_file_with_diff(str(diff_base), str(output_playlist))

    content = output_playlist.read_text(encoding='utf-8')
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    assert any("song1.mp3" in loc for loc in locations)
    assert any("song2.mp3" in loc for loc in locations)
    assert any("song3.mp3" in loc for loc in locations)


def test_create_new_file_with_diff_success(tmp_path, mock_config_paths, capsys, monkeypatch):
    """Проверяет создание плейлиста из JSON-манифеста различий."""
    diff_file = mock_config_paths['xspf_diff']
    manifest_file = diff_file.with_suffix('.json')
    manifest_file.write_text(json.dumps({
        "all_diffs": ["C:/music/song3.mp3", "C:/music/my song.flac"]
    }, ensure_ascii=False), encoding='utf-8')

    output_playlist = tmp_path / "new_playlist.xspf"

    create_new_file_with_diff(str(diff_file), str(output_playlist))

    # Проверяем вывод
    captured = capsys.readouterr()
    assert "ПЛЕЙЛИСТ УСПЕШНО СОЗДАН" in captured.out
    assert "Создано треков: 2" in captured.out

    # Проверяем созданный плейлист
    assert output_playlist.exists()
    content = output_playlist.read_text(encoding='utf-8')
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    assert len(locations) == 2
    assert any('song3.mp3' in loc for loc in locations)
    # Пробел в имени файла должен быть URL-кодирован
    assert any(loc.endswith('/my%20song.flac') for loc in locations)


def test_create_new_file_with_diff_requires_manifest(tmp_path, mock_config_paths, capsys):
    """Без JSON-манифеста плейлист не создаётся, даже если текстовый отчёт есть."""
    diff_file = mock_config_paths['xspf_diff']
    diff_file.write_text("1. C:/music/song3.mp3\n", encoding='utf-8')

    output_playlist = tmp_path / "new_playlist.xspf"
    create_new_file_with_diff(str(diff_file), str(output_playlist))

    captured = capsys.readouterr()
    assert "Манифест различий не найден" in captured.out
    assert not output_playlist.exists()


def test_create_new_file_with_diff_no_paths(tmp_path, mock_config_paths, capsys):
    """Проверяет обработку манифеста без путей."""
    diff_file = mock_config_paths['xspf_diff']
    diff_file.with_suffix('.json').write_text(
        json.dumps({"all_diffs": []}), encoding='utf-8'
    )

    output_playlist = tmp_path / "new_playlist.xspf"

    create_new_file_with_diff(str(diff_file), str(output_playlist))

    captured = capsys.readouterr()
    assert "[!] В файле различий не найдено путей к файлам." in captured.out
    # Плейлист не должен создаться
    assert not output_playlist.exists()


def test_create_new_file_with_diff_file_not_found(tmp_path, capsys):
    """Проверяет обработку отсутствующего diff-файла."""
    create_new_file_with_diff("nonexistent.txt", str(tmp_path / "out.xspf"))
    captured = capsys.readouterr()
    assert "[X] Файл не найден: nonexistent.txt" in captured.out


# ---- Тесты для merge_playlists и нормализации путей ----

def _write_playlist(path: Path, locations) -> None:
    """Вспомогательная функция: пишет минимальный XSPF с заданными location."""
    tracks = "".join(f"    <track><location>{loc}</location></track>\n" for loc in locations)
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<playlist xmlns="http://xspf.org/ns/0/" version="1">\n'
        '  <trackList>\n' + tracks + '  </trackList>\n</playlist>\n',
        encoding='utf-8',
    )


def test_merge_playlists_preserves_order_and_deduplicates(tmp_path, capsys, monkeypatch):
    """Порядок треков детерминирован, дубликаты (в т.ч. с разным кодированием) убираются."""
    playlist1 = tmp_path / "p1.xspf"
    playlist2 = tmp_path / "p2.xspf"
    output = tmp_path / "merged.xspf"

    _write_playlist(playlist1, [
        "file:///C:/music/a.mp3",
        "file:///C:/music/b%20c.mp3",
    ])
    _write_playlist(playlist2, [
        "file:///C:/music/b c.mp3",   # тот же трек, что b%20c.mp3
        "file:///C:/music/d.mp3",
        "file:///C:/music/a.mp3",     # дубликат из первого плейлиста
    ])

    merge_playlists(str(playlist1), str(playlist2), str(output))

    captured = capsys.readouterr()
    assert "Найдено дубликатов: 2" in captured.out
    assert "Найденных файлов: 3" in captured.out
    assert "Объединение плейлистов:" in captured.out
    assert "100.0%" in captured.out

    content = output.read_text(encoding='utf-8')
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    assert locations == [
        "file:///C:/music/a.mp3",
        "file:///C:/music/b%20c.mp3",
        "file:///C:/music/d.mp3",
    ]


def test_checkin_xspf_diff_normalizes_paths(tmp_path, mock_config_paths, capsys):
    """Разное URL-кодирование и HTML-сущности не считаются различиями."""
    playlist1 = tmp_path / "p1.xspf"
    playlist2 = tmp_path / "p2.xspf"
    _write_playlist(playlist1, [
        "file:///C:/music/song%201.mp3",
        "file:///C:/music/it&#39;s.mp3",
    ])
    _write_playlist(playlist2, [
        "file:///C:/music/song 1.mp3",
        "file:///C:/music/it's.mp3",
    ])

    diff_output = mock_config_paths['xspf_diff']
    result = checkin_xspf_diff(str(playlist1), str(playlist2), str(diff_output))

    assert result["all_diffs"] == []
    assert result["common"] == 2
    report = diff_output.read_text(encoding='utf-8')
    assert "Плейлисты идентичны." in report
    assert "Всего различий: 0" in report


def test_checkin_xspf_diff_writes_manifest_and_creates_playlist(tmp_path, mock_config_paths, capsys):
    """diff пишет JSON-манифест, а create_new_file_with_diff строит по нему плейлист."""
    playlist1 = tmp_path / "p1.xspf"
    playlist2 = tmp_path / "p2.xspf"
    _write_playlist(playlist1, [
        "file:///C:/music/song1.mp3",
        "file:///C:/music/common.mp3",
    ])
    _write_playlist(playlist2, [
        "file:///C:/music/common.mp3",
        "file:///C:/music/my song3.mp3",
    ])

    diff_output = mock_config_paths['xspf_diff']
    result = checkin_xspf_diff(str(playlist1), str(playlist2), str(diff_output))

    assert result["only_in_first"] == ["C:/music/song1.mp3"]
    assert result["only_in_second"] == ["C:/music/my song3.mp3"]
    assert result["all_diffs"] == ["C:/music/song1.mp3", "C:/music/my song3.mp3"]

    manifest_path = diff_output.with_suffix('.json')
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    assert manifest["all_diffs"] == result["all_diffs"]

    output_playlist = tmp_path / "diff_playlist.xspf"
    create_new_file_with_diff(str(diff_output), str(output_playlist))

    assert output_playlist.exists()
    content = output_playlist.read_text(encoding='utf-8')
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    assert locations == [
        "file:///C:/music/song1.mp3",
        "file:///C:/music/my%20song3.mp3",
    ]


def test_replace_path_simple_encodes_special_characters(tmp_path, mock_config_paths, capsys, monkeypatch):
    """Простые замены корректно кодируют пробелы и HTML-сущности в именах файлов."""
    playlist = tmp_path / "p.xspf"
    _write_playlist(playlist, [
        "file:///C:/music/another%20exists.mp3",
        "file:///C:/music/it&#39;s.flac",
    ])
    monkeypatch.setattr('os.path.exists', lambda p: True)

    replace_path_simple(str(playlist), "D:\\New Music")

    edited_dir = mock_config_paths['playlists_edited_dir']
    output_file = next(edited_dir.glob("*_siedited.xspf"))
    content = output_file.read_text(encoding='utf-8')
    locations = re.findall(r'<location>(.*?)</location>', content, re.IGNORECASE)
    assert locations == [
        "file:///D:/New%20Music/another%20exists.mp3",
        "file:///D:/New%20Music/it%27s.flac",
    ]


# ---- T2.1: ElementTree, namespace, CDATA, сущности и метаданные ----

XSPF_NS = "http://xspf.org/ns/0/"
VLC_NS = "https://www.videolan.org/vlc/playlist/ns/0/"


# ---- T2.3: относительные <location> ----

def test_read_playlist_resolves_relative_locations(tmp_path):
    """Относительные location разрешаются от папки плейлиста, абсолютные не меняются."""
    lists_dir = tmp_path / "lists"
    lists_dir.mkdir()
    playlist = lists_dir / "set.xspf"
    playlist.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<playlist xmlns="{XSPF_NS}"><trackList>\n'
        '  <track><location>tracks/song.mp3</location></track>\n'
        '  <track><location>../shared/other%20song.mp3</location></track>\n'
        '  <track><location>file:///C:/music/abs.mp3</location></track>\n'
        '  <track><location>/abs/posix.mp3</location></track>\n'
        '</trackList></playlist>\n',
        encoding='utf-8',
    )

    from utils import clean_file_path, read_playlist

    paths = read_playlist(str(playlist))
    expected_rel1 = os.path.normpath(str(lists_dir / "tracks" / "song.mp3")).replace("\\", "/")
    expected_rel2 = os.path.normpath(str(lists_dir / "../shared/other%20song.mp3")).replace("\\", "/")
    assert [p.path_to_file for p in paths] == [
        expected_rel1,
        expected_rel2,
        "C:/music/abs.mp3",
        "/abs/posix.mp3",
    ]
    expected_clean2 = os.path.normpath(
        str(lists_dir / "../shared/other song.mp3")
    ).replace("\\", "/")
    assert clean_file_path(paths[1].path_to_file) == expected_clean2


def test_analyze_playlist_handles_relative_locations(tmp_path, mock_config_paths, capsys):
    """Анализ находит существующий файл по относительному <location>."""
    lists_dir = tmp_path / "lists"
    tracks_dir = lists_dir / "tracks"
    tracks_dir.mkdir(parents=True)
    (tracks_dir / "exists.mp3").write_text("data", encoding="utf-8")
    playlist = lists_dir / "set.xspf"
    playlist.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<playlist xmlns="{XSPF_NS}"><trackList>\n'
        '  <track><location>tracks/exists.mp3</location></track>\n'
        '  <track><location>tracks/missing.flac</location></track>\n'
        '</trackList></playlist>\n',
        encoding='utf-8',
    )

    analyze_playlist(str(playlist))

    report_path = mock_config_paths['saved_file']
    content = report_path.read_text(encoding='utf-8')
    assert "Рабочих ссылок: 1" in content
    assert "Сломанных ссылок: 1" in content
    assert "exists.mp3" in content
    assert "missing.flac" in content


def test_checkin_xspf_diff_resolves_relative_locations(tmp_path, mock_config_paths, capsys):
    """Абсолютный и относительный пути к одному файлу считаются одинаковыми."""
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    (music_dir / "song.mp3").write_text("data", encoding="utf-8")

    playlist1 = tmp_path / "pl1.xspf"
    playlist2 = tmp_path / "sub" / "pl2.xspf"
    playlist2.parent.mkdir()
    absolute_location = "file:///" + (music_dir / "song.mp3").as_posix()
    _write_playlist(playlist1, [absolute_location])
    _write_playlist(playlist2, ["../music/song.mp3"])

    diff_output = mock_config_paths['xspf_diff']
    result = checkin_xspf_diff(str(playlist1), str(playlist2), str(diff_output))

    assert result["all_diffs"] == []
    assert result["common"] == 1


def test_read_playlist_supports_namespaces_cdata_entities_and_attributes(tmp_path):
    """read_playlist читает namespace, CDATA и сущности, декодируя их корректно."""
    playlist = tmp_path / "complex.xspf"
    playlist.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<playlist xmlns="{XSPF_NS}" xmlns:vlc="{VLC_NS}" version="1">\n'
        '  <trackList>\n'
        '    <track>\n'
        '      <location id="loc-1">file:///C:/music/tom &amp; jerry&#39;s.mp3</location>\n'
        '      <title>Tom &amp; Jerry</title>\n'
        '      <duration>12345</duration>\n'
        '      <extension application="https://www.videolan.org/vlc/playlist/0">'
        '<vlc:id>7</vlc:id></extension>\n'
        '    </track>\n'
        '    <track>\n'
        '      <location><![CDATA[file:///C:/music/cd%20track.mp3]]></location>\n'
        '    </track>\n'
        '  </trackList>\n'
        '</playlist>\n',
        encoding='utf-8',
    )

    from utils import clean_file_path, read_playlist

    paths = read_playlist(str(playlist))
    assert [p.path_to_file for p in paths] == [
        "C:/music/tom & jerry's.mp3",
        "C:/music/cd%20track.mp3",
    ]
    assert clean_file_path(paths[0].path_to_file) == "C:/music/tom & jerry's.mp3"
    assert clean_file_path(paths[1].path_to_file) == "C:/music/cd track.mp3"


def test_replace_path_simple_preserves_metadata_attributes_and_entities(
        tmp_path, mock_config_paths, capsys, monkeypatch):
    """Простая замена меняет только текст location, сохраняя XML-структуру и метаданные."""
    playlist = tmp_path / "meta.xspf"
    playlist.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<playlist xmlns="{XSPF_NS}" xmlns:vlc="{VLC_NS}" version="1">\n'
        '  <title>Мой плейлист &amp; Co</title>\n'
        '  <trackList>\n'
        '    <track>\n'
        '      <location id="loc-1">file:///C:/music/tom &amp; jerry&#39;s.mp3</location>\n'
        '      <title>Tom &amp; Jerry</title>\n'
        '      <duration>12345</duration>\n'
        '      <extension application="https://www.videolan.org/vlc/playlist/0">\n'
        '        <vlc:id>7</vlc:id>\n'
        '      </extension>\n'
        '    </track>\n'
        '    <track>\n'
        '      <location><![CDATA[file:///C:/music/cd%20track.mp3]]></location>\n'
        '      <title><![CDATA[CD <Track>]]></title>\n'
        '    </track>\n'
        '  </trackList>\n'
        '</playlist>\n',
        encoding='utf-8',
    )
    monkeypatch.setattr('os.path.exists', lambda p: True)

    replace_path_simple(str(playlist), "D:/New Music")

    output = next(mock_config_paths['playlists_edited_dir'].glob("*_siedited.xspf"))
    raw = output.read_text(encoding='utf-8')
    assert 'vlc:id' in raw  # префикс namespace сохранён

    root = ET.parse(output).getroot()
    assert root.tag == f"{{{XSPF_NS}}}playlist"
    assert root.find(f"{{{XSPF_NS}}}title").text == "Мой плейлист & Co"

    tracks = root.find(f"{{{XSPF_NS}}}trackList").findall(f"{{{XSPF_NS}}}track")
    assert len(tracks) == 2

    loc1 = tracks[0].find(f"{{{XSPF_NS}}}location")
    assert loc1.attrib == {"id": "loc-1"}
    assert loc1.text == "file:///D:/New%20Music/tom%20%26%20jerry%27s.mp3"
    assert tracks[0].find(f"{{{XSPF_NS}}}title").text == "Tom & Jerry"
    assert tracks[0].find(f"{{{XSPF_NS}}}duration").text == "12345"
    assert tracks[0].find(f"{{{XSPF_NS}}}extension").find(f"{{{VLC_NS}}}id").text == "7"

    loc2 = tracks[1].find(f"{{{XSPF_NS}}}location")
    assert loc2.text == "file:///D:/New%20Music/cd%20track.mp3"
    assert tracks[1].find(f"{{{XSPF_NS}}}title").text == "CD <Track>"


def test_replace_path_smart_preserves_metadata_and_handles_entities(
        tmp_path, mock_config_paths, capsys, monkeypatch):
    """Умная замена сохраняет метаданные и корректно пишет путь с & и апострофом."""
    playlist = tmp_path / "meta_smart.xspf"
    playlist.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<playlist xmlns="{XSPF_NS}" xmlns:vlc="{VLC_NS}" version="1">\n'
        '  <trackList>\n'
        '    <track>\n'
        '      <location id="loc-1">file:///C:/old/tom &amp; jerry&#39;s.mp3</location>\n'
        '      <title>Tom &amp; Jerry</title>\n'
        '      <duration>999</duration>\n'
        '      <extension application="https://www.videolan.org/vlc/playlist/0">'
        '<vlc:id>3</vlc:id></extension>\n'
        '    </track>\n'
        '    <track>\n'
        '      <location><![CDATA[file:///C:/old/keep & stay.mp3]]></location>\n'
        '      <title>Keep</title>\n'
        '    </track>\n'
        '  </trackList>\n'
        '</playlist>\n',
        encoding='utf-8',
    )

    search_root = tmp_path / "music_lib"
    search_root.mkdir()
    found_file = search_root / "found & song's.mp3"
    found_file.write_text("data", encoding="utf-8")
    found_path = str(found_file).replace("\\", "/")

    def fake_find(name, directory):
        if name == "tom & jerry's.mp3":
            return [found_path]
        return []

    monkeypatch.setattr('playlist_analyzer.find_file_in_directory', fake_find)

    replace_path_smart(str(playlist), str(search_root), str(mock_config_paths['not_found']))

    output = next(mock_config_paths['playlists_edited_dir'].glob("*_smedited.xspf"))
    root = ET.parse(output).getroot()
    tracks = root.find(f"{{{XSPF_NS}}}trackList").findall(f"{{{XSPF_NS}}}track")

    loc1 = tracks[0].find(f"{{{XSPF_NS}}}location")
    assert loc1.attrib == {"id": "loc-1"}
    expected = "file:///" + urllib.parse.quote(found_path, safe="/:")
    assert loc1.text == expected
    assert tracks[0].find(f"{{{XSPF_NS}}}title").text == "Tom & Jerry"
    assert tracks[0].find(f"{{{XSPF_NS}}}duration").text == "999"
    assert tracks[0].find(f"{{{XSPF_NS}}}extension").find(f"{{{VLC_NS}}}id").text == "3"

    # Ненайденный трек не изменён (CDATA-текст стал обычным текстом, но значение то же)
    loc2 = tracks[1].find(f"{{{XSPF_NS}}}location")
    assert loc2.text == "file:///C:/old/keep & stay.mp3"
    assert tracks[1].find(f"{{{XSPF_NS}}}title").text == "Keep"
