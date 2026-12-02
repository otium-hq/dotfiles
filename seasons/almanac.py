"""Season (from the date) and mode (light/dark)."""

import datetime as dt
import enum


class Season(enum.StrEnum):
    """Astronomical northern-hemisphere seasons."""

    SPRING = "spring"
    SUMMER = "summer"
    FALL = "fall"
    WINTER = "winter"


class Mode(enum.StrEnum):
    """Light or dark half of a palette, as darkman reports it."""

    LIGHT = "light"
    DARK = "dark"


SEASON_STARTS = [
    ((3, 20), Season.SPRING),
    ((6, 21), Season.SUMMER),
    ((9, 22), Season.FALL),
    ((12, 21), Season.WINTER),
]


def season_for(day: dt.date, override: Season | None) -> Season:
    """Season for `day`, unless cfg.yml pins one."""
    if override is not None:
        return override
    season = Season.WINTER
    for start, name in SEASON_STARTS:
        if (day.month, day.day) >= start:
            season = name
    return season
