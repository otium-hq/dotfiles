from seasons.almanac import Mode, Season
from seasons.palette import Colors, load_palette

FIXED = [
    "bg",
    "bg_alt",
    "bg_hl",
    "border",
    "fg",
    "fg_dim",
    "sel_bg",
    "sel_fg",
    "urgent",
]
FIXED += [f"c{n}" for n in range(16)]
TERRACOTTA = {Mode.LIGHT: "#b4543c", Mode.DARK: "#d2694d"}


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


def test_only_accents_change_between_seasons() -> None:
    """Only accents change between seasons."""
    # Arrange
    modes = list(Mode)

    # Act
    variants = {m: {s: _colors(s, m).model_dump() for s in Season} for m in modes}

    # Assert
    for mode in modes:
        for key in FIXED:
            assert len({v[key] for v in variants[mode].values()}) == 1, (mode, key)


def test_urgent_is_terracotta() -> None:
    """Urgent is terracotta."""
    # Arrange
    pairs = [(s, m) for s in Season for m in Mode]

    # Act
    urgents = {(s, m): _colors(s, m).urgent for s, m in pairs}

    # Assert
    assert all(urgents[(s, m)] == TERRACOTTA[m] for s, m in pairs)


def test_text_colors_pass_wcag_aa_on_paper() -> None:
    """Text colors pass wcag aa on paper."""
    # Arrange
    keys = [
        "fg",
        "fg_dim",
        "accent",
        "accent2",
        "c1",
        "c2",
        "c3",
        "c4",
        "c5",
        "c6",
        "c8",
    ]

    # Act
    ratios = {
        (s, m, k): _contrast(getattr(_colors(s, m), k), _colors(s, m).bg)
        for s in Season
        for m in Mode
        for k in keys
    }

    # Assert
    assert min(ratios.values()) >= 4.5, min(ratios, key=ratios.__getitem__)
