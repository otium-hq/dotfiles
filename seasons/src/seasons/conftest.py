import pytest

from seasons.almanac import Mode, Season
from seasons.palette import load_palette
from seasons.theme import Theme


@pytest.fixture
def winter_light() -> Theme:
    """Winter palette in light mode."""
    return Theme(
        season=Season.WINTER, mode=Mode.LIGHT, palette=load_palette(Season.WINTER)
    )
