import os
import xml.etree.ElementTree as ET
from pathlib import Path

from playlist_analyzer import analyze_playlist, replace_path_smart, stats
from utils import clean_file_path, read_playlist

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
XSPF_NS = "http://xspf.org/ns/0/"
VLC_NS = "https://www.videolan.org/vlc/playlist/ns/0/"


def test_examples_demo_playlists_before_and_after(tmp_path, monkeypatch):
    """Демо из examples/ действительно чинится умной заменой и сохраняет метаданные."""
    playlist = EXAMPLES_DIR / "playlist_demo.xspf"
    music_dir = EXAMPLES_DIR / "music"
    out_dir = tmp_path / "edited"

    monkeypatch.setattr("playlist_analyzer.get_playlists_edited_dir", lambda: str(out_dir))
    monkeypatch.setattr(
        "playlist_analyzer.get_saved_file_path",
        lambda: str(tmp_path / "broken_links.txt"),
    )

    # "До": 3 битые ссылки и 1 рабочая относительная
    stats.reset()
    try:
        analyze_playlist(str(playlist))
    finally:
        stats.reset()
    report_before = (tmp_path / "broken_links.txt").read_text(encoding="utf-8")
    assert "Всего файлов: 4" in report_before
    assert "Рабочих ссылок: 1" in report_before
    assert "Сломанных ссылок: 3" in report_before

    # Умная замена находит все файлы в examples/music (включая подпапку album)
    stats.reset()
    try:
        replace_path_smart(str(playlist), str(music_dir), str(tmp_path / "not_found.txt"))
    finally:
        stats.reset()

    assert "Отсутствующих файлов не найдено!" in (
        tmp_path / "not_found.txt"
    ).read_text(encoding="utf-8")

    edited = next(out_dir.glob("*_smedited.xspf"))
    repaired = read_playlist(str(edited))
    assert len(repaired) == 4
    assert all(os.path.exists(clean_file_path(p.path_to_file)) for p in repaired)

    # Метаданные и namespace сохранены
    root = ET.parse(edited).getroot()
    tracks = root.find(f"{{{XSPF_NS}}}trackList").findall(f"{{{XSPF_NS}}}track")
    assert tracks[0].find(f"{{{XSPF_NS}}}title").text == "Song One"
    assert tracks[0].find(f"{{{XSPF_NS}}}duration").text == "180000"
    assert tracks[2].find(f"{{{XSPF_NS}}}extension").find(f"{{{VLC_NS}}}id").text == "2"

    # "После": отчёт по исправленному плейлисту без сломанных ссылок
    stats.reset()
    try:
        analyze_playlist(str(edited))
    finally:
        stats.reset()
    report_after = (tmp_path / "broken_links_1.txt").read_text(encoding="utf-8")
    assert "Рабочих ссылок: 4" in report_after
    assert "Сломанных ссылок: 0" in report_after
