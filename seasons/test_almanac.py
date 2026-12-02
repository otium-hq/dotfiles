import datetime as dt

from seasons.almanac import Season, season_for


def test_season_for_uses_astronomical_starts() -> None:
    """Season for uses astronomical starts."""
    # Arrange
    days = [
        dt.date(2026, 3, 19),
        dt.date(2026, 3, 20),
        dt.date(2026, 12, 21),
        dt.date(2027, 1, 5),
    ]

    # Act
    seasons = [season_for(day, None) for day in days]

    # Assert
    assert seasons == [Season.WINTER, Season.SPRING, Season.WINTER, Season.WINTER]


def test_season_for_prefers_override() -> None:
    """Season for prefers override."""
    # Arrange
    day = dt.date(2026, 7, 1)

    # Act
    season = season_for(day, Season.FALL)

    # Assert
    assert season == Season.FALL
