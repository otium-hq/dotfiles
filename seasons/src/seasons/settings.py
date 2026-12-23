"""The package's own config: ~/.config/seasons/config.toml (location, pinned season, targets, wallpapers)."""

import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from seasons import browsers, targets
from seasons.almanac import Season
from seasons.sun import Location
from seasons.theme import Theme

SAMPLE = Path(__file__).with_name("config.sample.toml")
PATH = Path.home() / ".config/seasons/config.toml"

type Target = Literal[
    "ghostty", "rofi", "i3lock", "firefox", "chromium", "claude", "qutebrowser", "zed"
]

# Reason: each target writes only its own file or marked block, so any subset is safe to enable
TARGETS: dict[Target, Callable[[Theme, Path], None]] = {
    "ghostty": targets.apply_ghostty,
    "rofi": targets.apply_rofi,
    "i3lock": targets.apply_lock,
    "firefox": browsers.apply_firefox,
    "chromium": browsers.apply_chromium,
    "claude": targets.apply_claude,
    "qutebrowser": targets.apply_qutebrowser,
    "zed": targets.apply_zed,
}


class Settings(BaseModel):
    """What theme-apply needs: where the sun is, which apps to theme, which wallpapers to show."""

    location: Location
    season: Season | None = None
    targets: list[Target]
    wallpapers: dict[Season, list[str]]


def load_settings(path: Path) -> Settings:
    """Settings from the TOML file at `path`; fails on a missing file or an unknown target."""
    return Settings.model_validate(tomllib.loads(path.read_text()))
