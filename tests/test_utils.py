from pathlib import Path

from utils import get_unique_path, is_absolute_file_path


def test_get_unique_path_returns_same_when_free(tmp_path):
    """Свободный путь возвращается без изменений."""
    target = tmp_path / "report.txt"
    assert get_unique_path(str(target)) == str(target)


def test_get_unique_path_adds_incrementing_suffix(tmp_path):
    """Занятые имена получают суффиксы _1, _2, ... перед расширением."""
    target = tmp_path / "report.txt"
    target.write_text("first", encoding="utf-8")

    first = get_unique_path(str(target))
    assert first == str(tmp_path / "report_1.txt")
    Path(first).write_text("second", encoding="utf-8")

    second = get_unique_path(str(target))
    assert second == str(tmp_path / "report_2.txt")


def test_get_unique_path_treats_directory_as_occupied(tmp_path):
    """Каталог с тем же именем тоже считается занятым."""
    target = tmp_path / "report.txt"
    target.mkdir()
    assert get_unique_path(str(target)) == str(tmp_path / "report_1.txt")


def test_is_absolute_file_path_cross_platform():
    """Абсолютные пути Windows/UNC/POSIX распознаются на любой ОС."""
    assert is_absolute_file_path("C:/music/a.mp3")
    assert is_absolute_file_path("C:\\music\\a.mp3")
    assert is_absolute_file_path("/home/user/a.mp3")
    assert is_absolute_file_path("//server/share/a.mp3")
    assert not is_absolute_file_path("music/a.mp3")
    assert not is_absolute_file_path("../music/a.mp3")
    assert not is_absolute_file_path("")
