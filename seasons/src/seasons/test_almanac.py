import datetime as dt

from seasons.almanac import Season, season_for


def test_season_for_uses_meteorological_starts() -> None:
    """Season for uses the US meteorological starts (Mar 1, Jun 1, Sep 1, Dec 1)."""
    # Arrange
    days = [
        dt.date(2026, 2, 28),
        dt.date(2026, 3, 1),
        dt.date(2026, 5, 31),
        dt.date(2026, 6, 1),
        dt.date(2026, 8, 31),
        dt.date(2026, 9, 1),
        dt.date(2026, 11, 30),
        dt.date(2026, 12, 1),
        dt.date(2026, 12, 15),
    ]

    # Act
    seasons = [season_for(day, None, 51.5) for day in days]

    # Assert
    assert seasons == [
        Season.WINTER,
        Season.SPRING,
        Season.SPRING,
        Season.SUMMER,
        Season.SUMMER,
        Season.FALL,
        Season.FALL,
        Season.WINTER,
        Season.WINTER,
    ]


def test_season_for_prefers_override() -> None:
    """Season for prefers override."""
    # Arrange
    day = dt.date(2026, 7, 1)

    # Act
    season = season_for(day, Season.FALL, 51.5)

    # Assert
    assert season == Season.FALL


def test_season_for_shifts_two_seasons_in_the_southern_hemisphere() -> None:
    """Season for shifts by two below the equator, so seasons match the local sky."""
    # Arrange: 7 July is northern summer, which is southern winter; 7 January northern winter -> southern summer
    days = [
        (dt.date(2026, 7, 1), 51.5, Season.SUMMER),  # north
        (dt.date(2026, 7, 1), -33.9, Season.WINTER),  # south
        (dt.date(2026, 1, 7), -33.9, Season.SUMMER),  # south
        (dt.date(2026, 3, 25), -33.9, Season.FALL),  # south: northern spring -> fall
    ]

    # Act
    seasons = [season_for(day, None, lat) for day, lat, _ in days]

    # Assert
    assert seasons == [expected for _, _, expected in days]


def test_season_for_override_ignores_hemisphere() -> None:
    """A pinned season stays put regardless of latitude."""
    # Arrange
    day = dt.date(2026, 7, 1)

    # Act
    season = season_for(day, Season.SPRING, -33.9)

    # Assert
    assert season == Season.SPRING
