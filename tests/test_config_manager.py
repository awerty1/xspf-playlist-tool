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


def test_relative_mode_respected(tmp_path):
    """В режиме относительных путей значение возвращается как есть."""
    cm = ConfigManager(config_path=str(tmp_path / "config.ini"))
    cm.config.read_dict({
        "PATHS": {"first_playlist": "playlists/list.xspf"},
        "SETTINGS": {"use_relative_paths": "yes"},
    })
    assert cm.get_path("PATHS", "first_playlist") == "playlists/list.xspf"
