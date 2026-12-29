from seasons.almanac import Mode, Season
from seasons.palette import Colors, load_palette
import pytest
from seasons.theme import Theme


@pytest.fixture
def winter_light() -> Theme:
    """Winter palette in light mode."""
    return Theme(
        season=Season.WINTER, mode=Mode.LIGHT, palette=load_palette(Season.WINTER)
    )


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return float(0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2])


def _contrast(a: str, b: str) -> float:
    high, low = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def _colors(season: Season, mode: Mode) -> Colors:
    return load_palette(season).for_mode(mode)


def test_fall_and_winter_carry_their_own_palettes() -> None:
    """Old fall and winter palettes are restored."""
    # Arrange / Act / Assert
    assert _colors(Season.FALL, Mode.DARK).bg == "#1f1f28"  # Kanagawa Wave
    assert _colors(Season.FALL, Mode.LIGHT).bg == "#f7f5ee"  # Kanagawa Lotus
    assert _colors(Season.WINTER, Mode.DARK).bg == "#2e3440"  # Nord
    assert _colors(Season.WINTER, Mode.LIGHT).bg == "#ffffff"  # Polar, on white


def test_body_text_passes_wcag_aa() -> None:
    """Text colors pass wcag aa on paper."""
    # Arrange
    keys = ["fg"]

    # Act
    ratios = {
        (s, m, k): _contrast(getattr(_colors(s, m), k), _colors(s, m).bg)
        for s in Season
        for m in Mode
        for k in keys
    }

    # Assert
    assert min(ratios.values()) >= 4.5, min(ratios, key=ratios.__getitem__)


def test_winter_light_yellows_pass_wcag_aa() -> None:
    """Polar's yellows are readable on the paper background."""
    # Arrange
    colors = _colors(Season.WINTER, Mode.LIGHT)

    # Act
    ratios = {k: _contrast(getattr(colors, k), colors.bg) for k in ("c3", "c11")}

    # Assert
    assert min(ratios.values()) >= 4.5, ratios
