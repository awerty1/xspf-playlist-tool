from pathlib import Path

from config_manager import ConfigManager


def test_normalize_path_uses_forward_slashes_for_absolute_paths(tmp_path):
    """Абсолютные пути нормализуются с прямыми слэшами (как и относительные)."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    raw = str(tmp_path / "Music" / "playlist.xspf")
    normalized = cm.normalize_path(raw)
    assert "\\" not in normalized
    assert normalized == raw.replace("\\", "/")


def test_normalize_path_relative_to_exe_dir(tmp_path):
    """Относительный путь становится абсолютным от директории программы."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    normalized = cm.normalize_path("playlists/playlist.xspf")
    expected = (Path(cm.exe_dir) / "playlists" / "playlist.xspf").as_posix()
    assert normalized == expected


def test_default_config_has_no_goodbye_msg(tmp_path):
    """Прощальное сообщение больше не хранится в конфиге."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    assert "goodbye_msg" not in cm.default_config["SETTINGS"]


def test_init_default_config_in_memory_does_not_create_file(tmp_path):
    """Конфигурация по умолчанию может работать в памяти без создания config.ini."""
    config_path = tmp_path / "config.ini"
    cm = ConfigManager(config_path=str(config_path))

    cm.init_default_config_in_memory()

    assert not config_path.exists()
    assert {'PATHS', 'DIRECTORIES', 'FILES', 'SETTINGS'}.issubset(set(cm.config.sections()))
    saved_file = cm.get_path("FILES", "saved_file")
    assert saved_file.endswith("broken_links/broken_links.txt")


def test_relative_mode_respected(tmp_path):
    """Относительный режим влияет только на отображение, операции получают абсолютный путь."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    cm.config.read_dict({
        "PATHS": {"first_playlist": "playlists/list.xspf"},
        "SETTINGS": {"use_relative_paths": "yes"},
    })
    expected = (Path(cm.exe_dir) / "playlists" / "list.xspf").as_posix()
    assert cm.get_path("PATHS", "first_playlist") == expected
    assert cm.get_display_path("PATHS", "first_playlist") == "playlists/list.xspf"


def test_relative_display_keeps_external_paths_absolute(tmp_path):
    """Внешние пути (вне папки программы) остаются абсолютными даже в относительном режиме."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    external = tmp_path / "external" / "movie.mkv"
    cm.config.read_dict({
        "PATHS": {"new_path": external.as_posix()},
        "SETTINGS": {"use_relative_paths": "yes"},
    })
    assert cm.get_display_path("PATHS", "new_path") == external.as_posix()


def test_get_language_defaults_to_english(tmp_path):
    """Без ключа language и при некорректном значении используется английский."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    assert cm.get_language() == "en"
    cm.config.read_dict({"SETTINGS": {"language": "xx"}})
    assert cm.get_language() == "en"
    cm.config.read_dict({"SETTINGS": {"language": "ru"}})
    assert cm.get_language() == "ru"


def test_show_all_parameters_does_not_treat_settings_as_paths(tmp_path, monkeypatch, capsys):
    """Параметры SETTINGS (auto_create_dirs, use_relative_paths) выводятся как есть."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    cm.config.read_dict(cm.default_config)
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    cm.show_all_parameters()
    out = capsys.readouterr().out
    assert "auto_create_dirs = yes" in out
    assert "use_relative_paths = no" in out
    assert "language = en" in out
