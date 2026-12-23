import json
from pathlib import Path

import pytest

from seasons.almanac import Mode, Season
from seasons.palette import load_palette
from seasons.targets import apply_zed
from seasons.theme import Theme


@pytest.mark.parametrize(
    ("mode", "background"), [(Mode.DARK, "#2e3440"), (Mode.LIGHT, "#d8dee9")]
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
