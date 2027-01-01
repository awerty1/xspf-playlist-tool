import console
import i18n
import ui


def test_default_language_is_english():
    i18n.set_language(i18n.DEFAULT_LANGUAGE)
    assert i18n.DEFAULT_LANGUAGE == "en"
    assert "successfully exited" in i18n.t("goodbye.message")
    assert i18n.t("goodbye.message") != "Вы успешно вышли из программы. Хорошего вам дня!"


def test_language_switch_and_fallback():
    assert i18n.set_language("ru") == "ru"
    assert "вышли" in i18n.t("goodbye.message")
    assert i18n.normalize_language("EN") == "en"
    assert i18n.normalize_language("de") == "en"
    assert i18n.set_language("unknown") == "en"


def test_missing_translation_key_returns_key():
    assert i18n.t("does.not.exist") == "does.not.exist"


def test_t_accepts_key_as_format_argument():
    """Параметр key не конфликтует с позиционным аргументом key функции t()."""
    i18n.set_language("en")
    text = i18n.t("config.param.enter_value", key="new_path")
    assert "new_path" in text


def test_confirm_prompt_localized():
    i18n.set_language("en")
    assert "(y/N)" in i18n.t("config.defaults.confirm")
    i18n.set_language("ru")
    assert "(д/Н)" in i18n.t("config.defaults.confirm")


def test_config_editor_actions_ordered_with_exit_last():
    """Пункты редактора конфига пронумерованы по порядку, выход — в конце."""
    keys = [
        "config.action.edit",
        "config.action.show",
        "config.action.toggle_language",
        "config.action.toggle_paths",
        "config.action.path_help",
        "config.action.defaults",
        "config.action.save",
        "config.action.exit_no_save",
    ]
    for language in ("en", "ru"):
        i18n.set_language(language)
        for number, key in enumerate(keys, 1):
            assert i18n.t(key).startswith(f"{number}. ")
        assert "exit" in i18n.t(keys[-1]).lower() or "выйти" in i18n.t(keys[-1]).lower()


def test_console_color_can_be_disabled_and_ignores_no_color_env(monkeypatch):
    console.set_color_enabled(False)
    try:
        assert not console.color_enabled()
        assert console.colorize("text", console.Style.ERROR) == "text"
    finally:
        console.set_color_enabled(None)

    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(console, "_stream_supports_color", lambda stream=None: True)
    assert not console.color_enabled()


def test_console_markers_are_ascii(capsys):
    console.set_color_enabled(False)
    try:
        console.print_error("boom")
        console.print_success("ok")
        console.print_warning("careful")
        console.print_info("note")
    finally:
        console.set_color_enabled(None)
    out = capsys.readouterr().out
    assert "[X] boom" in out
    assert "[OK] ok" in out
    assert "[!] careful" in out
    assert "[i] note" in out


def test_ui_menu_has_no_emoji_or_box_drawing(monkeypatch, capsys):
    i18n.set_language("en")
    monkeypatch.setattr(ui, "clear_screen", lambda: None)
    ui.display_menu()
    out = capsys.readouterr().out
    assert "MENU" in out
    for symbol in ("✓", "✗", "⚠", "📁", "📊", "💾", "─", "│", "█", "░"):
        assert symbol not in out
    assert "[OK]" in out or "[X]" in out


def test_ui_show_message_english_and_russian(capsys):
    i18n.set_language("en")
    ui.show_message("hello", "success")
    assert "SUCCESS" in capsys.readouterr().out
    i18n.set_language("ru")
    ui.show_message("привет", "success")
    assert "УСПЕХ" in capsys.readouterr().out


def test_print_section_colors_rules_and_aligns_title(capsys):
    console.set_color_enabled(True)
    try:
        console.print_section(" TITLE", width=10, leading_blank=False, trailing_blank=False)
    finally:
        console.set_color_enabled(None)
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    assert lines[0].startswith(console.Style.HEADER)
    assert lines[2].startswith(console.Style.HEADER)
    assert "  TITLE" in lines[1]
