import json
import threading
from pathlib import Path

import subprocess

import pytest

from seasons.targets import (
    apply_ghostty,
    apply_claude,
    apply_lock,
    apply_rofi,
    replace_block,
    write_in_place,
    write_qutebrowser,
)
from seasons.theme import Theme
from seasons.almanac import Mode, Season
from seasons.palette import load_palette


@pytest.fixture
def winter_light() -> Theme:
    """Winter palette in light mode."""
    return Theme(
        season=Season.WINTER, mode=Mode.LIGHT, palette=load_palette(Season.WINTER)
    )


def test_apply_ghostty_writes_paper_background(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply ghostty writes paper background."""
    # Arrange
    path = tmp_path / ".config/ghostty/theme"

    # Act
    apply_ghostty(winter_light, tmp_path)

    # Assert
    assert "background = #d8dee9" in path.read_text()
    assert "palette = 16=#" in path.read_text()


def test_apply_ghostty_keeps_the_inode(tmp_path: Path, winter_light: Theme) -> None:
    """Apply ghostty keeps the inode."""
    # Arrange: ghostty's theme watcher loses a replaced file
    path = tmp_path / ".config/ghostty/theme"
    path.parent.mkdir(parents=True)
    path.write_text("old")
    inode = path.stat().st_ino

    # Act
    apply_ghostty(winter_light, tmp_path)

    # Assert
    assert path.stat().st_ino == inode


def test_apply_ghostty_reloads_a_running_instance(
    tmp_path: Path, winter_light: Theme, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Apply ghostty tells the running app to reload its config."""
    # Arrange: Ghostty doesn't watch its config file for changes
    calls: list[list[str]] = []

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr("seasons.targets.subprocess.run", run)

    # Act
    apply_ghostty(winter_light, tmp_path)

    # Assert
    assert calls[0] == ["pgrep", "-x", "ghostty"]
    assert calls[1][:2] == ["gdbus", "call"]
    assert "reload-config" in calls[1]


def test_apply_ghostty_skips_reload_when_not_running(
    tmp_path: Path, winter_light: Theme, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Apply ghostty doesn't call D-Bus when no instance is running."""
    # Arrange
    calls: list[list[str]] = []

    def run(argv: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 1, "", "")

    monkeypatch.setattr("seasons.targets.subprocess.run", run)

    # Act
    apply_ghostty(winter_light, tmp_path)

    # Assert
    assert calls == [["pgrep", "-x", "ghostty"]]


def test_apply_rofi_uses_season_accent(tmp_path: Path, winter_light: Theme) -> None:
    """Apply rofi uses season accent."""
    # Arrange
    path = tmp_path / ".config/rofi/season.rasi"

    # Act
    apply_rofi(winter_light, tmp_path)

    # Assert
    assert "accent: #6c8e8e;" in path.read_text()


def test_apply_lock_writes_bare_hex(tmp_path: Path, winter_light: Theme) -> None:
    """Apply lock writes bare hex."""
    # Arrange
    path = tmp_path / ".cache/theme/lock-color"

    # Act
    apply_lock(winter_light, tmp_path)

    # Assert
    assert path.read_text() == "d8dee9\n"


def test_apply_claude_sets_ansi_theme_and_keeps_other_settings(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply claude sets ansi theme and keeps other settings."""
    # Arrange
    path = tmp_path / ".claude/settings.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"theme": "dark-ansi", "model": "opus"}))

    # Act
    apply_claude(winter_light, tmp_path)

    # Assert
    assert json.loads(path.read_text()) == {"theme": "light-ansi", "model": "opus"}


def test_apply_claude_survives_two_runs_at_once(
    tmp_path: Path, winter_light: Theme, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Apply claude lets concurrent hook runs both swap settings.json in."""
    # Arrange: darkman can run theme-apply twice at once (old + new script)
    path = tmp_path / ".claude/settings.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"theme": "dark-ansi"}))
    barrier = threading.Barrier(2, timeout=5)
    original = json.dumps

    def dumps(settings: object, indent: int) -> str:
        text = original(settings, indent=indent)
        barrier.wait()
        return text

    monkeypatch.setattr("seasons.targets.json.dumps", dumps)
    errors: list[BaseException] = []

    def run() -> None:
        try:
            apply_claude(winter_light, tmp_path)
        except BaseException as error:
            errors.append(error)

    # Act
    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    # Assert
    assert errors == []
    assert json.loads(path.read_text())["theme"] == "light-ansi"


def test_replace_block_is_idempotent_and_keeps_user_text(tmp_path: Path) -> None:
    """Replace block is idempotent and keeps user text."""
    # Arrange
    path = tmp_path / "user.js"
    path.write_text("mine;\n")

    # Act
    replace_block(path, "one;\n")
    replace_block(path, "two;\n")

    # Assert
    assert (
        path.read_text()
        == "mine;\n\n/* >>> theme-apply */\ntwo;\n/* <<< theme-apply */\n"
    )


def test_apply_claude_without_settings_creates_nothing(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply claude leaves a home without Claude Code alone."""
    # Arrange
    path = tmp_path / ".claude/settings.json"

    # Act
    apply_claude(winter_light, tmp_path)

    # Assert
    assert not path.exists()


def test_apply_claude_leaves_matching_settings_untouched(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply claude doesn't rewrite settings that already match."""
    # Arrange
    path = tmp_path / ".claude/settings.json"
    path.parent.mkdir()
    path.write_text('{"theme":"light-ansi"}')

    # Act
    apply_claude(winter_light, tmp_path)

    # Assert
    assert path.read_text() == '{"theme":"light-ansi"}'


def test_write_in_place_skips_unchanged_text(tmp_path: Path) -> None:
    """Write in place doesn't touch a file whose text already matches."""
    # Arrange
    path = tmp_path / "theme.toml"
    path.write_text("same")
    before = path.stat().st_mtime_ns

    # Act
    write_in_place(path, "same")

    # Assert
    assert path.stat().st_mtime_ns == before


def test_write_qutebrowser_renders_season_py(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Write qutebrowser renders season.py with the active colors."""
    # Arrange
    path = tmp_path / ".config/qutebrowser/season.py"

    # Act
    write_qutebrowser(winter_light, tmp_path)

    # Assert
    assert 'preferred_color_scheme = "light"' in path.read_text()
