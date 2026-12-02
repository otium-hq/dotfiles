import datetime as dt
from zoneinfo import ZoneInfo

from seasons.config import Location
from seasons.sun import solar_time, sun_hours

CHICAGO = Location(lat=41.9, lng=-87.6)
TZ = ZoneInfo("America/Chicago")


def test_sun_hours_matches_chicago_solstice() -> None:
    """Sun hours matches chicago solstice."""
    # Arrange
    day = dt.date(2026, 6, 21)

    # Act
    sunrise, sunset = sun_hours(day, CHICAGO, TZ)

    # Assert: 05:15 and 20:29 CDT per NOAA
    assert abs(sunrise - 5.25) < 0.1
    assert abs(sunset - 20.48) < 0.1


def test_solar_time_maps_sunrise_and_sunset_to_six_and_eighteen() -> None:
    """Solar time maps sunrise and sunset to six and eighteen."""
    # Arrange
    day = dt.date(2026, 12, 2)
    sunrise, sunset = sun_hours(day, CHICAGO, TZ)
    midnight = dt.datetime.combine(day, dt.time(), TZ)

    # Act
    hours = [
        solar_time(midnight + dt.timedelta(hours=h), CHICAGO)[0]
        for h in (sunrise, sunset)
    ]

    # Assert
    assert [round(h, 3) for h in hours] == [6.0, 18.0]


def test_solar_day_turns_over_at_sunrise() -> None:
    """Solar day turns over at sunrise."""
    # Arrange
    before_dawn = dt.datetime(2026, 12, 2, 3, 0, tzinfo=TZ)

    # Act
    _, day = solar_time(before_dawn, CHICAGO)

    # Assert
    assert day == dt.date(2026, 12, 1)
