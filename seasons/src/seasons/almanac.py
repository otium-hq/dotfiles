"""Season (from the date) and mode (light/dark)."""

import datetime as dt
import enum


class Season(enum.StrEnum):
    """Meteorological northern-hemisphere seasons (US convention)."""

    SPRING = "spring"
    SUMMER = "summer"
    FALL = "fall"
    WINTER = "winter"


class Mode(enum.StrEnum):
    """Light or dark half of a palette, as darkman reports it."""

    LIGHT = "light"
    DARK = "dark"


SEASON_STARTS = [
    ((3, 1), Season.SPRING),
    ((6, 1), Season.SUMMER),
    ((9, 1), Season.FALL),
    ((12, 1), Season.WINTER),
]

# Reason: the starts above are northern-hemisphere, so below the equator the local
# season is the opposite one: spring <-> fall and summer <-> winter (two steps around the cycle).
_SHIFT = 2


def season_for(day: dt.date, override: Season | None, lat: float) -> Season:
    """Season for `day` at latitude `lat`, unless the config pins one."""
    if override is not None:
        return override
    season = Season.WINTER
    for start, name in SEASON_STARTS:
        if (day.month, day.day) >= start:
            season = name
    if lat < 0:
        order = list(Season)
        season = order[(order.index(season) + _SHIFT) % len(order)]
    return season
