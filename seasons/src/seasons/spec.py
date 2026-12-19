"""The versioned spec the phone consumes: seasons, palettes, wallpaper sets and golden vectors."""

import datetime as dt
import json
from typing import TypedDict
from zoneinfo import ZoneInfo

from seasons.almanac import Season, season_for
from seasons.sun import Location
from seasons.palette import load_palette
from seasons.sun import solar_time
from seasons.wallpaper import frame_for, load_sets

SPEC_VERSION = 2

# Reference cases for the golden vectors. `set` names a wallpapers.toml entry whose
# frames the phone must reproduce; the cases span seasons, hemispheres and times of day.
GOLDEN_CASES = [
    ("2026-03-25", "12:00", "America/Chicago", 41.9, -87.6, "dome"),
    ("2026-07-01", "12:00", "America/Chicago", 41.9, -87.6, "dome"),
    ("2026-12-21", "00:30", "America/Chicago", 41.9, -87.6, "dome"),
    ("2026-07-01", "12:00", "Australia/Sydney", -33.9, 151.2, "dome"),
    ("2026-01-07", "15:00", "Australia/Sydney", -33.9, 151.2, "dome"),
    ("2026-07-01", "13:30", "Europe/London", 51.5, -0.1, "firewatch-mountains"),
]


class GoldenVector(TypedDict):
    """One golden case: the reference season, solar hour and frame for a known instant."""

    date: str
    time: str
    tz: str
    lat: float
    lng: float
    set: str
    season: str
    solar_hour: float
    frame: int


class Spec(TypedDict):
    """The whole versioned spec."""

    version: int
    seasons: list[dict[str, object]]
    hemisphere: dict[str, str]
    palettes: dict[str, dict[str, object]]
    wallpapers: dict[str, dict[str, object]]
    golden: list[GoldenVector]


def _season_starts() -> list[dict[str, object]]:
    """Northern-hemisphere meteorological starts (US), in calendar order."""
    return [
        {"month": 3, "day": 1, "season": "spring"},
        {"month": 6, "day": 1, "season": "summer"},
        {"month": 9, "day": 1, "season": "fall"},
        {"month": 12, "day": 1, "season": "winter"},
    ]


def _palettes() -> dict[str, dict[str, object]]:
    """Every season's dark and light colors, from palettes/*.toml."""
    return {
        season: load_palette(Season(season)).model_dump(mode="json")
        for season in Season
    }


def _wallpapers() -> dict[str, dict[str, object]]:
    """Wallpaper sets with their source URL and frames by solar hour."""
    out: dict[str, dict[str, object]] = {}
    for name, spec in load_sets().items():
        out[name] = {
            "source": spec.source,
            "hourly": spec.hourly,
            "frames": [[hour, frame] for hour, frame in spec.frames],
        }
    return out


def _golden() -> list[GoldenVector]:
    """Golden vectors: (date, time, tz, lat, lng) -> season, solar hour and frame."""
    sets = load_sets()
    vectors: list[GoldenVector] = []
    for date_str, time_str, tz_name, lat, lng, set_name in GOLDEN_CASES:
        tz = ZoneInfo(tz_name)
        at = dt.datetime.combine(
            dt.date.fromisoformat(date_str), dt.time.fromisoformat(time_str), tz
        )
        location = Location(lat=lat, lng=lng)
        hour, _ = solar_time(at, location)
        vectors.append(
            GoldenVector(
                date=date_str,
                time=time_str,
                tz=tz_name,
                lat=lat,
                lng=lng,
                set=set_name,
                season=str(season_for(at.date(), None, lat)),
                solar_hour=round(hour, 3),
                frame=frame_for(sets[set_name], hour),
            )
        )
    return vectors


def build_spec() -> Spec:
    """The whole spec, ready to ship."""
    return Spec(
        version=SPEC_VERSION,
        seasons=_season_starts(),
        hemisphere={"rule": "lat < 0 shifts the season by two"},
        palettes=_palettes(),
        wallpapers=_wallpapers(),
        golden=_golden(),
    )


def spec_json() -> str:
    """Spec as one JSON document."""
    return json.dumps(build_spec(), indent=2) + "\n"
