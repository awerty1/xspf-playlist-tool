# Примеры / Examples

Основная документация: [README.ru.md](../README.ru.md) ([English](../README.md)).

В папке `examples/` лежит небольшой демонстрационный набор: плейлист «до» и папка
с файлами-заглушками, которые этот плейлист должен найти после умной замены путей.

```
examples/
├── playlist_demo.xspf          # демо-плейлист с битыми и относительной ссылками
├── music/
│   ├── song_one.mp3
│   ├── Artist - Song Two.mp3
│   ├── relative_working.mp3
│   └── album/
│       └── song three & more.flac
└── README.md
```

> Файлы в `music/` — текстовые заглушки с аудио-расширениями, а не настоящая музыка.
> Они нужны только чтобы программа увидела, что файл существует.

Демо показывает сразу несколько возможностей:

- битые абсолютные пути к старой папке `C:/old/library/...`;
- рабочую относительную ссылку `music/relative_working.mp3` (разрешается от папки плейлиста);
- имена с пробелами и `&` (кодирование `%20`, `%26`);
- сохранение метаданных трека (`title`, `duration`, `extension` / `vlc:id`);
- умную замену, которая ищет файлы по имени во вложенных папках.

## Шаг 1. Анализ «до»

Запустите программу с демо-плейлистом и выберите пункт **1** (анализ):

```powershell
python main.py examples/playlist_demo.xspf
```

Ожидаемый результат в отчёте `broken_links/broken_links.txt`:

```
Всего файлов: 4
Рабочих ссылок: 1
Сломанных ссылок: 3
```

Сломанные ссылки:

1. `C:/old/library/song_one.mp3`
2. `C:/old/library/Artist - Song Two.mp3`
3. `C:/old/library/album/song three & more.flac`

Рабочая ссылка:

- `.../examples/music/relative_working.mp3` — относительный путь из плейлиста,
  разрешённый относительно папки `examples/`.

## Шаг 2. Указываем папку с музыкой

Для умной замены (пункт 3) нужен параметр `directory_path`. Укажите в `config.ini`
рядом с программой:

```ini
[PATHS]
directory_path = examples/music
```

Можно указать и абсолютный путь, например `C:/Projects/xspf-playlist-tool/examples/music`.
Если файла `config.ini` ещё нет, его можно создать копированием `config_example.ini`
или через пункт **0** меню (изменить параметр `directory_path`, затем сохранить и выйти).

## Шаг 3. Умная замена

Выберите пункт **3** (умная замена путей). Программа найдёт все 4 файла в `examples/music`
(включая вложенную папку `album`) и создаст:

- `playlists_edited/playlist_demo_smedited.xspf` — плейлист «после»;
- `broken_links/files_not_found.txt` — отчёт «Отсутствующих файлов не найдено!».

Фрагмент «после» (путь к `examples/music` будет вашим абсолютным путём):

```xml
<track>
  <location>file:///.../examples/music/Artist%20-%20Song%20Two.mp3</location>
  <title>Artist - Song Two</title>
  <duration>214000</duration>
  <extension application="https://www.videolan.org/vlc/playlist/0">
    <vlc:id>1</vlc:id>
  </extension>
</track>
```

## Шаг 4. Проверка «после»

Проанализируйте отредактированный плейлист (пункт **1**):

```powershell
python main.py playlists_edited/playlist_demo_smedited.xspf
```

Ожидаемый результат в новом отчёте (`broken_links/broken_links_1.txt`, т.к. старый
отчёт не перезаписывается):

```
Всего файлов: 4
Рабочих ссылок: 4
Сломанных ссылок: 0
```

## Итог «до / после»

| | До (`examples/playlist_demo.xspf`) | После (`playlist_demo_smedited.xspf`) |
|---|---|---|
| Рабочих ссылок | 1 | 4 |
| Сломанных ссылок | 3 | 0 |
| Пути в `<location>` | старые и относительный | абсолютные `file:///` |
| Метаданные (`title`, `duration`, `extension`) | сохранены | сохранены |

Сгенерированные отчёты и плейлисты лежат в `broken_links/` и `playlists_edited/` — эти
папки не коммитятся, их можно удалить после демонстрации.
