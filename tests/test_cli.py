import pytest

import main as main_module
import styling_constants as sc


def _write_playlist(path, *locations):
    tracks = "".join(
        f"<track><location>file:///{loc}</location></track>" for loc in locations
    )
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<playlist xmlns="http://xspf.org/ns/0/" version="1">\n'
        f"  <trackList>{tracks}</trackList>\n"
        "</playlist>",
        encoding="utf-8",
    )
    return path


def test_cli_analyze_with_report(tmp_path, capsys):
    playlist = _write_playlist(
        tmp_path / "list.xspf",
        (tmp_path / "missing_one.mp3").as_posix(),
    )
    report = tmp_path / "report.txt"

    code = main_module.main([
        "analyze", str(playlist), "--report", str(report),
        "--lang", "en", "--no-color",
    ])

    assert code == 0
    assert report.exists()
    assert "ANALYSIS RESULTS" in capsys.readouterr().out


def test_cli_analyze_missing_file_returns_2(tmp_path, capsys):
    missing = tmp_path / "nope.xspf"

    code = main_module.main(["analyze", str(missing), "--lang", "en"])

    assert code == 2
    captured = capsys.readouterr()
    assert "not found" in captured.err.lower()


def test_cli_merge_positions_output(tmp_path):
    first = _write_playlist(tmp_path / "a.xspf", "C:/music/one.mp3")
    second = _write_playlist(
        tmp_path / "b.xspf", "C:/music/one.mp3", "C:/music/two.mp3",
    )
    output = tmp_path / "merged.xspf"

    code = main_module.main([
        "merge", str(first), str(second), "--output", str(output), "--no-color",
    ])

    assert code == 0
    assert output.exists()
    content = output.read_text(encoding="utf-8")
    assert "one.mp3" in content
    assert "two.mp3" in content


def test_cli_diff_and_from_diff(tmp_path, capsys):
    first = _write_playlist(tmp_path / "a.xspf", "C:/music/one.mp3")
    second = _write_playlist(tmp_path / "b.xspf", "C:/music/two.mp3")
    report = tmp_path / "diff.txt"
    output = tmp_path / "diff_playlist.xspf"

    code = main_module.main([
        "diff", str(first), str(second),
        "--report", str(report), "--no-color",
    ])
    assert code == 0
    assert report.exists()
    manifest = report.with_suffix(".json")
    assert manifest.exists()

    code = main_module.main([
        "from-diff", "--diff-file", str(report),
        "--output", str(output), "--no-color",
    ])
    assert code == 0
    assert output.exists()
    assert "one.mp3" in output.read_text(encoding="utf-8")


def test_cli_from_diff_without_manifest_returns_1(tmp_path, capsys):
    report = tmp_path / "diff.txt"
    report.write_text("no manifest", encoding="utf-8")
    code = main_module.main(["from-diff", "--diff-file", str(report), "--no-color"])
    assert code == 1
    assert "manifest" in capsys.readouterr().err.lower()


def test_cli_global_options_after_subcommand(tmp_path, capsys):
    playlist = _write_playlist(tmp_path / "list.xspf", "C:/music/one.mp3")
    code = main_module.main([
        "analyze", str(playlist), "--lang", "ru", "--no-color",
    ])
    assert code == 0
    out = capsys.readouterr().out
    assert "РЕЗУЛЬТАТЫ АНАЛИЗА" in out


def test_cli_invalid_argument_exit_code_2(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main_module.main(["analyze"])
    assert exc_info.value.code == 2


def test_version_flag_prints_app_version(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main_module.main(["--version"])
    assert exc_info.value.code == 0
    assert sc.APP_VERSION in capsys.readouterr().out


def test_help_localized_in_russian(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main_module.main(["--lang", "ru", "--help"])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "Язык интерфейса" in out
    assert "диагностика и ремонт" in out
    assert "analyze" in out
    assert "merge" in out
