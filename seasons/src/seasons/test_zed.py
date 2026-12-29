import json
from pathlib import Path

import pytest

from seasons.almanac import Mode, Season
from seasons.palette import load_palette
from seasons.targets import apply_zed
from seasons.theme import Theme


@pytest.mark.parametrize(
    ("mode", "background"), [(Mode.DARK, "#2e3440"), (Mode.LIGHT, "#ffffff")]
)
def test_apply_zed_follows_the_mode_under_one_name(
    tmp_path: Path, mode: Mode, background: str
) -> None:
    """Zed's theme changes color in place, so its settings never have to change."""
    # Arrange
    winter = Theme(season=Season.WINTER, mode=mode, palette=load_palette(Season.WINTER))

    # Act
    apply_zed(winter, tmp_path)

    # Assert
    config = tmp_path / ".config/zed"
    [theme] = json.loads((config / "themes/otium.json").read_text())["themes"]
    assert theme["appearance"] == mode
    assert theme["style"]["editor.background"] == background
    assert (
        json.loads((config / "global_settings.json").read_text())["theme"]
        == theme["name"]
    )


def test_apply_zed_polar_has_a_white_editor_between_blue_bars(tmp_path: Path) -> None:
    """Polar's editor is white for contrast; the title and status bars carry the blue."""
    # Arrange
    polar = Theme(
        season=Season.WINTER, mode=Mode.LIGHT, palette=load_palette(Season.WINTER)
    )

    # Act
    apply_zed(polar, tmp_path)

    # Assert
    [theme] = json.loads((tmp_path / ".config/zed/themes/otium.json").read_text())[
        "themes"
    ]
    style = theme["style"]
    assert style["editor.background"] == "#ffffff"
    assert style["title_bar.background"] == "#d8dee9"
    assert style["status_bar.background"] == "#d8dee9"


def test_apply_zed_leaves_existing_global_settings_alone(tmp_path: Path) -> None:
    """A file someone else put there stays as it is."""
    # Arrange
    winter = Theme(
        season=Season.WINTER, mode=Mode.DARK, palette=load_palette(Season.WINTER)
    )
    path = tmp_path / ".config/zed/global_settings.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"theme": "One Dark"}')

    # Act
    apply_zed(winter, tmp_path)

    # Assert
    assert path.read_text() == '{"theme": "One Dark"}'
