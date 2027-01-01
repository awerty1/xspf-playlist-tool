**English** | [Русский](README.ru.md)

# XSPF Playlist Tool

[![CI](https://github.com/awerty1/xspf-playlist-tool/actions/workflows/ci.yml/badge.svg)](https://github.com/awerty1/xspf-playlist-tool/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/awerty1/xspf-playlist-tool)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

Console utility for diagnosing and repairing XSPF playlists (VLC): finding broken links,
simple and smart path replacement, comparing two playlists, creating a playlist from
differences, and merging playlists.

- **No runtime dependencies** — only the Python standard library.
- **Interactive menu** in the console (menu items `0`–`9`; interface messages are in Russian).
- **Safe by default** — existing reports and playlists are never overwritten.

![XSPF Playlist Tool demo](docs/screenshot.svg)

## Features

- **Analyze broken links** — checks every `<location>` in an XSPF playlist and writes a report
  with working and broken paths.
- **Simple path replacement** — replaces the base folder for all tracks when files live in a
  single directory (no subfolders).
- **Smart path replacement** — searches a selected folder recursively by file name, updates
  the playlist in place in a new file, and reports missing files and duplicates.
- **Compare two playlists** — finds common and unique tracks and produces a human-readable
  `xspf_diff.txt` report plus a JSON manifest (`xspf_diff.json`) for the next operation.
- **Create a playlist from differences** — builds a new XSPF file from the tracks unique to
  one playlist, using the JSON manifest.
- **Merge playlists** — combines two playlists into a new one, removing duplicates and
  preserving order.

## Quick start (3 commands)

Requires **Python 3.11+**. Nothing to install — runtime uses the standard library only.

```bash
git clone https://github.com/awerty1/xspf-playlist-tool.git
cd xspf-playlist-tool
python main.py examples/playlist_demo.xspf
```

The interactive menu opens. To try the full repair scenario, follow
[`examples/README.md`](examples/README.md).

### Windows executable

Download `XSPF_Playlist_Tool.exe` from [GitHub Releases](https://github.com/awerty1/xspf-playlist-tool/releases)
and run it with a playlist path (or drag and drop a `.xspf` file onto the exe):

```powershell
.\XSPF_Playlist_Tool.exe path\to\playlist.xspf
```

## Command line usage

```bash
python main.py
python main.py path/to/playlist.xspf
python main.py path/to/playlist1.xspf path/to/playlist2.xspf
```

- Up to two positional playlist paths are accepted: the first becomes the main playlist and
  the second becomes the second playlist for the current session.
- Playlist paths work even without `config.ini` — defaults are used in memory for that run.
- In Windows, dropping a `.xspf` file onto `XSPF_Playlist_Tool.exe` passes its path as an argument.

## Menu

| # | Action |
|---|---|
| `0` | Edit `config.ini` interactively |
| `1` | Analyze broken paths |
| `2` | Simple path replacement |
| `3` | Smart path replacement |
| `4` | Compare two playlists |
| `5` | Create a playlist from differences |
| `6` | Merge two playlists |
| `7` | Reload settings from config |
| `8` | Show current settings |
| `9` | Exit |

## Outputs and safety

| Operation | Result |
|---|---|
| Analyze | `broken_links/broken_links.txt` |
| Simple replacement | `playlists_edited/<name>_siedited.xspf` |
| Smart replacement | `playlists_edited/<name>_smedited.xspf` and `broken_links/files_not_found.txt` |
| Compare | `broken_links/xspf_diff.txt` + `xspf_diff.json` |
| Playlist from diff | `playlists/diff_playlist.xspf` |
| Merge | `playlists_edited/merged_playlist.xspf` |

Existing reports and playlists are never overwritten: if the target file already exists, a
`_1`, `_2`, ... suffix is added (for example, `xspf_diff.txt` -> `xspf_diff_1.txt`). The
`_siedited` and `_smedited` suffixes are intentional file names. If smart replacement finds
no matching files, no new playlist is created (only the report is written).

## XSPF handling

- Playlists are read and edited with `xml.etree.ElementTree`.
- Namespaces and prefixes (`xspf`, `vlc`) are preserved; track metadata (`title`, `duration`,
  `extension`, `vlc:id`), attributes, XML entities (`&amp;`, `&#39;`) and CDATA are kept on edit.
- `<location>` values are written as `file:///` plus URL-encoded paths.
- Relative `<location>` paths are resolved relative to the playlist's folder; absolute
  Windows/POSIX/UNC paths are left as-is.

## Configuration

`config.ini` is looked up next to the script (or next to the exe). On the first normal launch
it is created with defaults; `config_example.ini` is a reference template. Paths can be
absolute, relative to the program directory, or use Windows environment variables. Main keys:

- `[PATHS]` — `first_playlist`, `second_playlist`, `diff_playlist`, `new_path`,
  `directory_path`.
- `[DIRECTORIES]` and `[FILES]` — where edited playlists and reports are written.
- `[SETTINGS]` — `auto_create_dirs`, `use_relative_paths`, `show_debug_info`.

Playlist paths passed on the command line are applied to the current session only and are not
saved to `config.ini`.

## Development

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

`requirements.txt` contains test dependencies only (`pytest`). CI runs tests on Ubuntu,
Windows and macOS with Python 3.11, 3.12 and 3.13.

Build the Windows executable with PyInstaller:

```powershell
pip install pyinstaller
pyinstaller --clean --noconfirm main.spec
```

Pushing a tag like `v1.0.0` triggers the `Release` workflow: it builds the exe on Windows,
smoke-tests it, uploads it as a workflow artifact and attaches it to the GitHub Release.

## Project structure

```text
main.py                # Entry point and interactive menu loop
ui.py                  # Console output, colors, menu and input helpers
playlist_analyzer.py   # Core operations: analyze, replace, diff, merge
utils.py               # XSPF helpers, path utilities, file search, statistics
config_manager.py      # config.ini handling and path normalization
config.py              # Config path getters
styling_constants.py   # UI constants and messages
tests/                 # pytest suite (uses tmp_path, never touches real files)
examples/              # Demo playlist, placeholder music and walkthrough
docs/                  # README image assets
config_example.ini     # Config template for documentation
main.spec              # PyInstaller build specification
TASKS.md               # Backlog and roadmap
```

## License

[MIT](LICENSE)
