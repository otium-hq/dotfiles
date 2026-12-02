"""Seasonal OTIUM palettes from palettes/<season>.toml."""

import tomllib
from pathlib import Path

from pydantic import BaseModel

from seasons.almanac import Mode, Season

PALETTES = Path(__file__).resolve().parent / "palettes"


class Colors(BaseModel):
    """One mode of a palette: semantic UI keys plus the 16 ANSI and 2 indexed colors."""

    bg: str
    bg_alt: str
    bg_hl: str
    border: str
    fg: str
    fg_dim: str
    sel_bg: str
    sel_fg: str
    accent: str
    accent2: str
    urgent: str
    c0: str
    c1: str
    c2: str
    c3: str
    c4: str
    c5: str
    c6: str
    c7: str
    c8: str
    c9: str
    c10: str
    c11: str
    c12: str
    c13: str
    c14: str
    c15: str
    c16: str
    c17: str


class Meta(BaseModel):  # noqa: D101
    name: str


class Palette(BaseModel):
    """Both modes of one season."""

    meta: Meta
    dark: Colors
    light: Colors

    def for_mode(self, mode: Mode) -> Colors:
        """The half of the palette `mode` uses."""
        return self.light if mode == Mode.LIGHT else self.dark


def load_palette(season: Season) -> Palette:
    """Read the palette file for `season`."""
    return Palette(**tomllib.loads((PALETTES / f"{season}.toml").read_text()))
