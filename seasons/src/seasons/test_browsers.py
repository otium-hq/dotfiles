import json
from pathlib import Path

from seasons.browsers import apply_chromium, apply_firefox
from seasons.theme import Theme
import pytest
from seasons.almanac import Mode, Season
from seasons.palette import load_palette


@pytest.fixture
def winter_light() -> Theme:
    """Winter palette in light mode."""
    return Theme(
        season=Season.WINTER, mode=Mode.LIGHT, palette=load_palette(Season.WINTER)
    )


def test_apply_firefox_themes_dev_edition_profiles_only(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply firefox themes dev edition profiles only."""
    # Arrange
    profiles = tmp_path / ".mozilla/firefox"
    (profiles / "abc.dev-edition-default").mkdir(parents=True)
    (profiles / "xyz.default-release").mkdir()

    # Act
    apply_firefox(winter_light, tmp_path)

    # Assert
    assert (
        "#d8dee9"
        in (profiles / "abc.dev-edition-default/chrome/userChrome.css").read_text()
    )
    assert (
        "legacyUserProfileCustomizations"
        in (profiles / "abc.dev-edition-default/user.js").read_text()
    )
    assert not (profiles / "xyz.default-release/chrome").exists()


def test_apply_chromium_writes_theme_and_flags(
    tmp_path: Path, winter_light: Theme
) -> None:
    """Apply chromium writes theme and flags."""
    # Arrange
    folder = tmp_path / ".local/share/theme/chromium"

    # Act
    apply_chromium(winter_light, tmp_path)

    # Assert
    manifest = json.loads((folder / "manifest.json").read_text())
    assert manifest["theme"]["colors"]["omnibox_background"] == [216, 222, 233]
    assert (
        f"--load-extension={folder}"
        in (tmp_path / ".config/chromium-flags.conf").read_text().splitlines()
    )
