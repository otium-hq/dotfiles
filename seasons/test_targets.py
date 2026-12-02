import json
from pathlib import Path

from seasons.targets import (
    apply_alacritty,
    apply_claude,
    apply_lock,
    apply_rofi,
    replace_block,
    write_in_place,
    write_qutebrowser,
)
from seasons.theme import Theme


def test_apply_alacritty_writes_paper_background(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply alacritty writes paper background."""
    # Arrange
    path = tmp_path / ".config/alacritty/theme.toml"

    # Act
    apply_alacritty(winter_light, tmp_path)

    # Assert
    assert 'background = "#faf7f0"' in path.read_text()


def test_apply_alacritty_keeps_the_inode(tmp_path: Path, winter_light: Theme) -> None:
    """Apply alacritty keeps the inode."""
    # Arrange: alacritty's file watcher loses a replaced file
    path = tmp_path / ".config/alacritty/theme.toml"
    path.parent.mkdir(parents=True)
    path.write_text("old")
    inode = path.stat().st_ino

    # Act
    apply_alacritty(winter_light, tmp_path)

    # Assert
    assert path.stat().st_ino == inode


def test_apply_rofi_uses_season_accent(tmp_path: Path, winter_light: Theme) -> None:
    """Apply rofi uses season accent."""
    # Arrange
    path = tmp_path / ".config/rofi/season.rasi"

    # Act
    apply_rofi(winter_light, tmp_path)

    # Assert
    assert "accent: #6e3b6e;" in path.read_text()


def test_apply_lock_writes_bare_hex(tmp_path: Path, winter_light: Theme) -> None:
    """Apply lock writes bare hex."""
    # Arrange
    path = tmp_path / ".cache/theme/lock-color"

    # Act
    apply_lock(winter_light, tmp_path)

    # Assert
    assert path.read_text() == "faf7f0\n"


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
