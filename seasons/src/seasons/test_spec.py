import json

from seasons.almanac import Season
from seasons.spec import GOLDEN_CASES, build_spec, spec_json


def test_spec_json_is_valid_and_complete() -> None:
    """Spec json parses and carries every section the phone needs."""
    # Arrange / Act
    spec = json.loads(spec_json())

    # Assert
    assert spec["version"] == 2
    assert [s["season"] for s in spec["seasons"]] == [
        "spring",
        "summer",
        "fall",
        "winter",
    ]
    assert set(spec["palettes"]) == set(Season)
    for palette in spec["palettes"].values():
        assert {"dark", "light"} <= set(palette)
    assert spec["wallpapers"]["dome"]["frames"] == [[6.0, 0], [18.0, 1]]
    assert spec["wallpapers"]["dome"]["source"].startswith("https://")
    assert len(spec["golden"]) == len(GOLDEN_CASES)


def test_golden_vectors_cover_both_hemispheres() -> None:
    """Golden vectors exercise the southern shift, not only northern seasons."""
    # Arrange / Act
    vectors = build_spec()["golden"]

    # Assert: Sydney on 1 July is southern winter; on 7 January it is southern summer
    by_key = {(v["date"], v["tz"]): v["season"] for v in vectors}
    assert by_key[("2026-07-01", "Australia/Sydney")] == "winter"
    assert by_key[("2026-01-07", "Australia/Sydney")] == "summer"


def test_golden_vectors_pick_day_and_night_frames() -> None:
    """Golden vectors include both the day and night frame of the reference set."""
    # Arrange / Act
    vectors = build_spec()["golden"]
    frames = {
        v["date"]: v["frame"]
        for v in vectors
        if v["set"] == "dome" and v["tz"] == "America/Chicago"
    }

    # Assert: dome is day (0) by noon, night (1) after midnight
    assert frames["2026-03-25"] == 0
    assert frames["2026-07-01"] == 0
    assert frames["2026-12-21"] == 1
