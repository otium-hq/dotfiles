import datetime as dt
import tomllib
from pathlib import Path

from seasons.palette import PALETTES
from seasons.wallpaper import (
    WallpaperSet,
    frame_for,
    image_for,
    load_sets,
    set_for_day,
    show,
)


def test_frame_for_picks_latest_started_frame() -> None:
    """Frame for picks latest started frame."""
    # Arrange
    spec = WallpaperSet(frames=[(6.0, 0), (18.0, 1)])

    # Act
    frames = [frame_for(spec, h) for h in (3.0, 6.0, 12.0, 19.0)]

    # Assert
    assert frames == [1, 0, 0, 1]


def test_frame_for_hourly_set_uses_the_hour() -> None:
    """Frame for hourly set uses the hour."""
    # Arrange
    spec = WallpaperSet(hourly=True)

    # Act
    frame = frame_for(spec, 13.7)

    # Assert
    assert frame == 13


def test_set_for_day_rotates_daily() -> None:
    """Set for day rotates daily."""
    # Arrange
    names = ["a", "b", "c"]
    day = dt.date(2026, 12, 2)

    # Act
    picks = [set_for_day(names, day + dt.timedelta(days=n)) for n in range(3)]

    # Assert
    assert sorted(picks) == names


def test_image_for_finds_frame_file_in_set_dir(tmp_path: Path) -> None:
    """Image for finds frame file in set dir."""
    # Arrange
    (tmp_path / "dome").mkdir()
    (tmp_path / "dome/1.jpg").write_bytes(b"")
    sets = {"dome": WallpaperSet(frames=[(6.0, 0), (18.0, 1)])}

    # Act
    image = image_for(sets, ["dome"], 20.0, dt.date(2026, 12, 2), tmp_path)

    # Assert
    assert image == tmp_path / "dome/1.jpg"


def test_load_sets_reads_wallpapers_toml() -> None:
    """Load sets reads every set in wallpapers.toml."""
    # Arrange
    expected = {"dome", "snowy-valley", "firewatch-mountains"}

    # Act
    sets = load_sets()

    # Assert
    assert expected <= set(sets)
    assert sets["firewatch-mountains"].hourly


def test_show_skips_an_image_already_shown(tmp_path: Path) -> None:
    """Show paints once, then skips the same image unless forced."""
    # Arrange
    image, marker = tmp_path / "1.jpg", tmp_path / "marker"
    painted: list[Path] = []

    def paint(path: Path) -> bool:
        painted.append(path)
        return True

    # Act
    show(image, marker, False, paint)
    show(image, marker, False, paint)
    show(image, marker, True, paint)

    # Assert
    assert painted == [image, image]


def test_show_leaves_marker_when_painting_fails(tmp_path: Path) -> None:
    """Show doesn't record an image the painter failed to set."""
    # Arrange
    marker = tmp_path / "marker"

    # Act
    show(tmp_path / "1.jpg", marker, False, lambda _: False)

    # Assert
    assert not marker.exists()


def test_palette_wallpapers_are_all_known_sets() -> None:
    """Every wallpaper a palette names is defined in wallpapers.toml."""
    # Arrange
    sets = load_sets()

    # Act
    named = {
        name
        for path in PALETTES.glob("*.toml")
        for name in tomllib.loads(path.read_text())
        .get("meta", {})
        .get("wallpapers", [])
    }

    # Assert
    assert named <= set(sets)
