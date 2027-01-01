"""
Единый слой консольного вывода: семантическая палитра, ASCII-маркеры и
автоматическое отключение цветов вне TTY (а также при заданном NO_COLOR).
"""

import os
import sys

import styling_constants as sc


_color_override: bool | None = None


class Style:
    """Семантическая палитра цветов, используемая всеми модулями."""

    HEADER = sc.Color.CYAN + sc.Color.BOLD
    SECTION = sc.Color.CYAN
    SUCCESS = sc.Color.GREEN
    WARNING = sc.Color.YELLOW
    ERROR = sc.Color.RED
    ERROR_BOLD = sc.Color.RED + sc.Color.BOLD
    INFO = sc.Color.YELLOW
    NOTE = sc.Color.YELLOW
    DIM = sc.Color.DIM
    PROMPT = sc.Color.YELLOW + sc.Color.BOLD
    RESULT_HEADER = sc.Color.GREEN + sc.Color.BOLD
    PLAIN = sc.Color.RESET


def _stream_supports_color(stream=None) -> bool:
    stream = stream if stream is not None else sys.stdout
    try:
        return bool(stream.isatty())
    except (AttributeError, OSError, ValueError):
        return False


def color_enabled() -> bool:
    """Включены ли ANSI-цвета для текущего вывода."""
    if _color_override is not None:
        return _color_override
    if os.environ.get("NO_COLOR"):
        return False
    return _stream_supports_color()


def set_color_enabled(enabled: bool | None) -> None:
    """Принудительно включает/выключает цвета (None — автоопределение)."""
    global _color_override
    _color_override = enabled


def colorize(text: str, color_code: str) -> str:
    """Оборачивает текст в ANSI-код, если цвета включены."""
    if not color_code or not color_enabled():
        return text
    return f"{color_code}{text}{sc.Color.RESET}"


# Обратная совместимость с ui.color_text
def color_text(text: str, color_code: str) -> str:
    return colorize(text, color_code)


def print_line(text: str = "") -> None:
    """Печатает строку как есть."""
    print(text)


def print_blank() -> None:
    print()


def print_error(message: str, file=None) -> None:
    """Печатает ошибку с ASCII-маркером [X]."""
    print(colorize(f"[X] {message}", Style.ERROR), file=file)


def print_success(message: str) -> None:
    """Печатает успех с ASCII-маркером [OK]."""
    print(colorize(f"[OK] {message}", Style.SUCCESS))


def print_warning(message: str) -> None:
    """Печатает предупреждение с ASCII-маркером [!]."""
    print(colorize(f"[!] {message}", Style.WARNING))


def print_info(message: str) -> None:
    """Печатает информационное сообщение с ASCII-маркером [i]."""
    print(colorize(f"[i] {message}", Style.INFO))


def print_note(message: str, indent: str = "   ") -> None:
    """Печатает пояснение/подсказку желтым цветом без маркера."""
    print(colorize(f"{indent}{message}", Style.NOTE))


def print_prompt(prompt: str) -> str:
    """Запрашивает ввод с цветным приглашением."""
    return input(colorize(prompt, Style.PROMPT))


def print_rule(width: int = sc.PROGRAM_HEADER_WIDTH,
               color_code: str | None = None) -> None:
    """Печатает горизонтальную линию из '=' нужного цвета."""
    print(colorize("=" * width, color_code or Style.HEADER))


def print_header_rule(width: int = sc.PROGRAM_HEADER_WIDTH) -> None:
    print_rule(width, Style.HEADER)


def print_section(title: str, color_code: str | None = None,
                  width: int = sc.PROGRAM_HEADER_WIDTH,
                  leading_blank: bool = True,
                  trailing_blank: bool = True) -> None:
    """Печатает единообразный окрашенный заголовок секции."""
    color_code = color_code or Style.HEADER
    title_color = color_code if sc.Color.BOLD in color_code else color_code + sc.Color.BOLD
    if leading_blank:
        print()
    print(colorize("=" * width, color_code))
    print(colorize(f"  {title.strip()}", title_color))
    print(colorize("=" * width, color_code))
    if trailing_blank:
        print()
