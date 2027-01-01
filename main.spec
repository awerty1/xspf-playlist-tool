# -*- mode: python ; coding: utf-8 -*-

import sys
import platform

block_cipher = None

# Добавление файлов данных
datas = [
    ('config.py', '.'),
    ('playlist_analyzer.py', '.'),
    ('utils.py', '.'),
    ('config_manager.py', '.'),
    ('LICENSE', '.'),
    ('README.md', '.'),
    ('playlists/.gitkeep', 'playlists'),
    ('playlists_edited/.gitkeep', 'playlists_edited'),
    ('broken_links/.gitkeep', 'broken_links'),
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=['configparser'],  # Добавляем модуль для работы с .ini
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# --- Определение платформы и настройка EXE ---
# Определяем имя исполняемого файла в зависимости от ОС
exe_name = 'XSPF_Playlist_Tool'
if platform.system() == 'Windows':
    exe_name += '.exe'
elif platform.system() == 'Darwin': # macOS
    exe_name += '.app' # Или просто 'XSPF_Playlist_Tool' для бинарника внутри .app
    # Для .app bundle, возможно, понадобится дополнительная настройка, или PyInstaller сам создаст структуру

# Определяем путь к иконке (если используется)
icon_path = None # Пока без иконки, или задайте путь
# if platform.system() == 'Windows':
#     icon_path = 'icon_windows.ico'
# elif platform.system() == 'Darwin':
#     icon_path = 'icon_mac.icns'
# elif platform.system() == 'Linux':
#     icon_path = 'icon_linux.ico' # Linux обычно не использует иконку исполняемого файла напрямую

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name = exe_name,
    #name='XSPF_Playlist_Tool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path,  # Используем динамический путь к иконке
)