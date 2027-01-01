import configparser

import pytest

import main as main_module
from config_manager import config_manager


def test_get_cli_playlist_paths_returns_empty_without_args():
    assert main_module.get_cli_playlist_paths([]) == []


def test_get_cli_playlist_paths_ignores_options_and_absolutizes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    playlist = tmp_path / "my list.xspf"

    result = main_module.get_cli_playlist_paths(["--flag", "my list.xspf"])

    assert result == [str(playlist)]


def test_get_cli_playlist_paths_takes_at_most_two(tmp_path):
    paths = [str(tmp_path / f"p{i}.xspf") for i in range(3)]

    result = main_module.get_cli_playlist_paths(paths)

    assert result == paths[:2]


def test_apply_cli_playlists_sets_first_and_second(tmp_path, monkeypatch):
    first = tmp_path / "first.xspf"
    second = tmp_path / "second.xspf"
    first.write_text("<playlist/>", encoding="utf-8")
    second.write_text("<playlist/>", encoding="utf-8")
    monkeypatch.setattr(config_manager, "config", configparser.ConfigParser())

    main_module.apply_cli_playlists([str(first), str(second)])

    assert config_manager.get_path("PATHS", "first_playlist") == first.as_posix()
    assert config_manager.get_path("PATHS", "second_playlist") == second.as_posix()


def test_apply_cli_playlists_with_one_path_keeps_second(tmp_path, monkeypatch):
    first = tmp_path / "first.xspf"
    first.write_text("<playlist/>", encoding="utf-8")
    monkeypatch.setattr(config_manager, "config", configparser.ConfigParser())

    main_module.apply_cli_playlists([str(first)])

    assert config_manager.get_path("PATHS", "first_playlist") == first.as_posix()
    # Второй путь не передан — берётся значение по умолчанию из конфигурации
    assert config_manager.get_path("PATHS", "second_playlist").endswith(
        "playlists/playlist2.xspf"
    )


def test_main_with_cli_playlists_works_without_config(tmp_path, monkeypatch):
    """С аргументами-плейлистами программа стартует без config.ini и без вопросов."""
    first = tmp_path / "first.xspf"
    second = tmp_path / "second.xspf"
    first.write_text("<playlist/>", encoding="utf-8")
    second.write_text("<playlist/>", encoding="utf-8")
    config_path = tmp_path / "config.ini"

    monkeypatch.setattr(config_manager, "config_path", str(config_path))
    monkeypatch.setattr(config_manager, "config", configparser.ConfigParser())
    monkeypatch.setattr(config_manager, "create_directories", lambda: None)

    prompts = []
    monkeypatch.setattr(
        main_module.ui, "input_with_prompt",
        lambda prompt="": prompts.append(prompt) or "",
    )
    monkeypatch.setattr(
        main_module.ui, "display_menu",
        lambda: (_ for _ in ()).throw(KeyboardInterrupt()),
    )

    with pytest.raises(SystemExit):
        main_module.main([str(first), str(second)])

    assert prompts == []
    assert not config_path.exists()
    assert config_manager.get_path("PATHS", "first_playlist") == first.as_posix()
    assert config_manager.get_path("PATHS", "second_playlist") == second.as_posix()


def test_main_with_missing_cli_playlist_reports_error(tmp_path, monkeypatch):
    valid = tmp_path / "valid.xspf"
    valid.write_text("<playlist/>", encoding="utf-8")
    missing = tmp_path / "missing.xspf"
    messages = []
    monkeypatch.setattr(
        main_module.ui, "show_message",
        lambda message, msg_type="info": messages.append((message, msg_type)),
    )

    result = main_module.main([str(valid), str(missing)])

    assert result is None
    assert any(("не найден" in message or "not found" in message)
               and "missing.xspf" in message
               for message, _ in messages)
