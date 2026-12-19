"""Sunrise/sunset and the sun-synced "solar" clock the wallpapers run on."""

import datetime as dt
import math

from pydantic import BaseModel

J2000 = 2451545.0
UNIX_EPOCH_JD = 2440587.5


class Location(BaseModel):
    """Where the owner is, in degrees; lat < 0 is the southern hemisphere."""

    lat: float
    lng: float


def sun_hours(day: dt.date, location: Location, tz: dt.tzinfo) -> tuple[float, float]:
    """Sunrise and sunset on `day` as fractional local hours in `tz`."""
    # Reason: Wikipedia's "sunrise equation"; good to about a minute, plenty for wallpapers.
    rad, deg = math.radians, math.degrees
    noon_utc = dt.datetime(day.year, day.month, day.day, 12, tzinfo=dt.UTC)
    n = round(noon_utc.timestamp() / 86400 + UNIX_EPOCH_JD - J2000 + 0.0008)
    j_star = n - location.lng / 360
    m = (357.5291 + 0.98560028 * j_star) % 360
    c = (
        1.9148 * math.sin(rad(m))
        + 0.02 * math.sin(rad(2 * m))
        + 0.0003 * math.sin(rad(3 * m))
    )
    ecliptic = (m + c + 180 + 102.9372) % 360
    transit = (
        J2000
        + j_star
        + 0.0053 * math.sin(rad(m))
        - 0.0069 * math.sin(rad(2 * ecliptic))
    )
    declination = math.asin(math.sin(rad(ecliptic)) * math.sin(rad(23.4397)))
    lat = rad(location.lat)
    cos_w = (math.sin(rad(-0.833)) - math.sin(lat) * math.sin(declination)) / (
        math.cos(lat) * math.cos(declination)
    )
    # Reason: clamp so polar day/night gives 0h or 24h instead of a math domain error.
    w = deg(math.acos(max(-1.0, min(1.0, cos_w))))

    def to_local(julian: float) -> float:
        return _hour(dt.datetime.fromtimestamp((julian - UNIX_EPOCH_JD) * 86400, tz))

    return to_local(transit - w / 360), to_local(transit + w / 360)


def _hour(t: dt.datetime) -> float:
    return t.hour + t.minute / 60 + t.second / 3600 + t.microsecond / 3.6e9


def solar_time(now: dt.datetime, location: Location) -> tuple[float, dt.date]:
    """Map `now` (tz-aware) onto a canonical day where sunrise is 06:00 and sunset 18:00.

    Returns (solar hour, solar day). The solar day turns over at sunrise.
    """
    tz = now.tzinfo
    assert tz is not None, "solar_time needs an aware datetime"
    sunrise, sunset = sun_hours(now.date(), location, tz)
    t = _hour(now)
    if sunrise <= t < sunset:
        hour = 6 + 12 * (t - sunrise) / (sunset - sunrise)
    else:
        night = 24 - (sunset - sunrise)
        hour = (18 + 12 * ((t - sunset) % 24) / night) % 24
    day = now.date() - dt.timedelta(days=1) if t < sunrise else now.date()
    return hour, day
