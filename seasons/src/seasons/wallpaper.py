"""Pick the wallpaper frame for the current solar hour."""

import datetime as dt
import subprocess
import tomllib
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel

SETS_FILE = Path(__file__).resolve().parent / "wallpapers.toml"


class WallpaperSet(BaseModel):
    """A dynamic wallpaper: either explicit [solar hour, frame] pairs or 24 hourly frames."""

    source: str | None = None
    dir: Path | None = None
    hourly: bool = False
    frames: list[tuple[float, int]] = []


def load_sets(path: Path = SETS_FILE) -> dict[str, WallpaperSet]:
    """All sets in wallpapers.toml by name."""
    return {
        name: WallpaperSet(**spec)
        for name, spec in tomllib.loads(path.read_text()).items()
    }


def set_for_day(names: list[str], day: dt.date) -> str:
    """One set per solar day, rotating through `names`."""
    return names[day.toordinal() % len(names)]


def frame_for(spec: WallpaperSet, hour: float) -> int:
    """Frame shown at solar `hour`: the last one whose start has passed, wrapping past midnight."""
    if spec.hourly:
        return int(hour)
    frames = sorted(spec.frames)
    return next(
        (frame for start, frame in reversed(frames) if start <= hour), frames[-1][1]
    )


def image_for(
    sets: dict[str, WallpaperSet],
    names: list[str],
    hour: float,
    day: dt.date,
    root: Path,
) -> Path | None:
    """Image file for solar `hour` on solar `day`; None when the set isn't downloaded."""
    name = set_for_day(names, day)
    spec = sets[name]
    folder = spec.dir or root / name
    matches = sorted(folder.glob(f"{frame_for(spec, hour)}.*"))
    return matches[0] if matches else None


def feh(image: Path) -> bool:
    """Set the X root window to `image`; True on success."""
    return (
        subprocess.run(
            ["feh", "--no-fehbg", "--bg-fill", str(image)], check=False
        ).returncode
        == 0
    )


def show(image: Path, marker: Path, force: bool, paint: Callable[[Path], bool]) -> None:
    """Paint `image` unless `marker` says this X session already shows it."""
    if not force and marker.exists() and marker.read_text().strip() == str(image):
        return
    if paint(image):
        marker.write_text(f"{image}\n")
