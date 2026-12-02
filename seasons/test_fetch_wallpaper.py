import base64
import plistlib
from pathlib import Path

from seasons.fetch_wallpaper import (
    frame_order,
    heic_filename,
    schedule,
    set_name,
    wallpaper_id,
)


def test_wallpaper_id_accepts_url_or_id() -> None:
    """Wallpaper id accepts a full URL or a bare id."""
    # Arrange
    args = ["https://dynamicwallpaper.club/wallpaper/3mj0fahqhsv/", "3mj0fahqhsv"]

    # Act
    ids = [wallpaper_id(a) for a in args]

    # Assert
    assert ids == ["3mj0fahqhsv", "3mj0fahqhsv"]


def test_heic_filename_found_in_page() -> None:
    """Heic filename is read from the escaped storage ref in the page."""
    # Arrange
    # Reason: the page escapes "/" as a backslash followed by u002F
    slash = "\\u002F"
    page = f'x ref:"wallpapers{slash}abc{slash}Dome Day.heic" y'

    # Act
    found = [heic_filename(page, "abc"), heic_filename(page, "other")]

    # Assert
    assert found == ["Dome Day.heic", None]


def test_set_name_slugs_the_file_stem() -> None:
    """Set name slugs the HEIC file stem."""
    # Arrange
    filename = "Cerro Torre (4).heic"

    # Act
    name = set_name(filename)

    # Assert
    assert name == "cerro-torre-4"


def test_frame_order_follows_heif_dec_numbering() -> None:
    """Frame order sorts heif-dec's f-N.jpg numerically."""
    # Arrange
    paths = [Path("f-10.jpg"), Path("f-2.jpg"), Path("f-1.jpg")]

    # Act
    ordered = frame_order(paths)

    # Assert
    assert [p.name for p in ordered] == ["f-1.jpg", "f-2.jpg", "f-10.jpg"]


def test_schedule_decodes_apple_time_metadata() -> None:
    """Schedule decodes Apple's embedded time-of-day metadata."""
    # Arrange
    meta = {"ap": {"d": 1, "l": 0}, "ti": [{"i": 1, "t": 0.75}, {"i": 0, "t": 0.25}]}
    blob = base64.b64encode(plistlib.dumps(meta, fmt=plistlib.FMT_BINARY))
    heic = b'junk apple_desktop:h24="' + blob + b'" junk'

    # Act
    lines = schedule(heic)

    # Assert
    assert lines == [
        "h24: appearance {'d': 1, 'l': 0}",
        "  frame 0: 06.00h",
        "  frame 1: 18.00h",
    ]
