"""theme-apply: season (from the date) x mode (from darkman) -> every enabled app's colors.

Reads ~/.config/seasons/config.toml (copy config.sample.toml from this package).

theme-apply [dark|light]   render every target; mode defaults to `darkman get`
theme-apply wallpaper      set the sun-synced frame (theme-wallpaper.timer); re-applies all on a new season
theme-apply repaint        re-set the current frame even if unchanged (after xrandr changes)
theme-apply status         print season, mode, sun times and current frame
theme-apply status --json   the same facts as JSON
theme-apply spec --json     the versioned phone spec with golden vectors
"""

import datetime as dt
import json
import logging
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from seasons import spec, targets, wallpaper
from seasons.almanac import Mode, Season, season_for
from seasons.palette import load_palette
from seasons.settings import PATH, TARGETS, Settings, Target, load_settings
from seasons.sun import solar_time, sun_hours
from seasons.theme import Theme

CACHE = ".cache/theme"
WALLPAPERS = ".local/share/wallpapers"

log = logging.getLogger("theme-apply")


def current_mode(config: Settings, at: dt.datetime, reported: Mode | None) -> Mode:
    """Darkman's mode; the sun's when darkman isn't answering."""
    if reported is not None:
        return reported
    hour, _ = solar_time(at, config.location)
    return Mode.LIGHT if 6 <= hour < 18 else Mode.DARK


def resolve(config: Settings, mode: Mode, at: dt.datetime) -> Theme:  # noqa: D103
    season = season_for(at.date(), config.season, config.location.lat)
    return Theme(season=season, mode=mode, palette=load_palette(season))


def apply_all(theme: Theme, enabled: list[Target], home: Path) -> None:
    """Render the enabled targets and remember the season for the timer."""
    for name in enabled:
        TARGETS[name](theme, home)
    targets.write_in_place(home / CACHE / "season", f"{theme.season}\n")
    log.info("%s / %s (%s)", theme.season, theme.mode, theme.palette.meta.name)


def season_changed(home: Path, season: Season) -> bool:
    """True when the targets were last rendered for another season (or never)."""
    cached = home / CACHE / "season"
    return not cached.exists() or cached.read_text().strip() != season


def current_image(
    config: Settings, home: Path, at: dt.datetime
) -> tuple[str, Path | None]:
    """Name of today's wallpaper set and the frame for this solar hour."""
    hour, day = solar_time(at, config.location)
    names = config.wallpapers[season_for(at.date(), config.season, config.location.lat)]
    image = wallpaper.image_for(
        wallpaper.load_sets(), names, hour, day, home / WALLPAPERS
    )
    return wallpaper.set_for_day(names, day), image


def apply_wallpaper(
    config: Settings,
    home: Path,
    at: dt.datetime,
    marker: Path,
    paint: Callable[[Path], bool],
    force: bool = False,
) -> None:
    """Paint the current frame, if its set is downloaded."""
    _, image = current_image(config, home, at)
    if image:
        wallpaper.show(image, marker, force, paint)


def status(config: Settings, home: Path, at: dt.datetime, mode: Mode) -> str:
    """Report for `theme-apply status`."""
    assert at.tzinfo is not None
    sunrise, sunset = sun_hours(at.date(), config.location, at.tzinfo)
    name, image = current_image(config, home, at)

    def clock(hour: float) -> str:
        return f"{int(hour):02d}:{int(hour % 1 * 60):02d}"

    return (
        f"season    {season_for(at.date(), config.season, config.location.lat)}\nmode      {mode}\n"
        f"sunrise   {clock(sunrise)}\nsunset    {clock(sunset)}\n"
        f"solar     {clock(solar_time(at, config.location)[0])}\nwallpaper {name}: {image}\n"
    )


def status_json(config: Settings, home: Path, at: dt.datetime, mode: Mode) -> str:
    """The same facts as `status`, as one JSON object for scripts and the phone."""
    assert at.tzinfo is not None
    sunrise, sunset = sun_hours(at.date(), config.location, at.tzinfo)
    name, image = current_image(config, home, at)
    return (
        json.dumps(
            {
                "season": str(
                    season_for(at.date(), config.season, config.location.lat)
                ),
                "mode": str(mode),
                "sunrise": sunrise,
                "sunset": sunset,
                "solar_hour": solar_time(at, config.location)[0],
                "wallpaper_set": name,
                "wallpaper": str(image) if image else None,
            },
            indent=2,
        )
        + "\n"
    )


def darkman_mode() -> Mode | None:
    """`darkman get`, or None when darkman isn't running."""
    try:
        out = subprocess.run(
            ["darkman", "get"], capture_output=True, text=True, timeout=5, check=False
        ).stdout
        return Mode(out.strip())
    except OSError, ValueError, subprocess.TimeoutExpired:
        return None


def main() -> None:
    """CLI glue: real clock, real $HOME, darkman and feh."""
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    # Reason: spec is for other implementations and must work on a machine with no config yet
    if sys.argv[1:] == ["spec", "--json"]:
        sys.stdout.write(spec.spec_json())
        return
    config, home, at = (
        load_settings(PATH),
        Path.home(),
        dt.datetime.now().astimezone(),
    )
    # Reason: the runtime dir is wiped at logout, so a fresh X session always repaints.
    marker = (
        Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
        / "theme-wallpaper"
    )

    def apply(mode: Mode | None) -> None:
        apply_all(
            resolve(config, current_mode(config, at, mode or darkman_mode()), at),
            config.targets,
            home,
        )
        apply_wallpaper(config, home, at, marker, wallpaper.feh)

    match sys.argv[1:]:
        case [] | ["dark" | "light"] as args:
            apply(Mode(args[0]) if args else None)
        case ["wallpaper"] if season_changed(
            home, season_for(at.date(), config.season, config.location.lat)
        ):
            apply(None)
        case ["wallpaper"]:
            apply_wallpaper(config, home, at, marker, wallpaper.feh)
        case ["repaint"]:
            apply_wallpaper(config, home, at, marker, wallpaper.feh, force=True)
        case ["status"]:
            sys.stdout.write(
                status(config, home, at, current_mode(config, at, darkman_mode()))
            )
        case ["status", "--json"]:
            sys.stdout.write(
                status_json(config, home, at, current_mode(config, at, darkman_mode()))
            )
        case _:
            sys.exit(__doc__)
