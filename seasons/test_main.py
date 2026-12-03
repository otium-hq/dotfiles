import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

from seasons.almanac import Mode, Season
from seasons.config import Config
from seasons.main import (
    apply_all,
    apply_wallpaper,
    current_image,
    current_mode,
    resolve,
    season_changed,
    status,
)

TZ = ZoneInfo("America/Chicago")
NOON = dt.datetime(2026, 12, 2, 12, 0, tzinfo=TZ)
MIDNIGHT = dt.datetime(2026, 12, 2, 0, 30, tzinfo=TZ)
CONFIG = Config(
    location={"lat": 41.9, "lng": -87.6},
    season=Season.SUMMER,
    wallpapers={Season.SUMMER: ["dome"]},
    fonts={"display": "D", "ui": "U", "mono": "M", "emoji": "E"},
    git={"name": "n", "email": "e@x"},
    openclaw={"version": "1", "gateway": "g"},
)


def _dome(home: Path) -> Path:
    folder = home / ".local/share/wallpapers/dome"
    folder.mkdir(parents=True)
    (folder / "0.jpg").write_bytes(b"")
    (folder / "1.jpg").write_bytes(b"")
    return folder


def test_resolve_honours_season_override_and_mode() -> None:
    """Resolve honours the cfg.yml season override and the given mode."""
    # Arrange
    mode = Mode.DARK

    # Act
    theme = resolve(CONFIG, mode, NOON)

    # Assert
    assert (theme.season, theme.mode, theme.colors.accent) == (
        Season.SUMMER,
        Mode.DARK,
        "#74a8d1",
    )


def test_current_mode_prefers_darkman() -> None:
    """Current mode takes darkman's answer over the sun."""
    # Arrange
    reported = Mode.DARK

    # Act
    mode = current_mode(CONFIG, NOON, reported)

    # Assert
    assert mode == Mode.DARK


def test_current_mode_falls_back_to_the_sun() -> None:
    """Current mode follows the sun when darkman doesn't answer."""
    # Arrange
    times = [NOON, MIDNIGHT]

    # Act
    modes = [current_mode(CONFIG, at, None) for at in times]

    # Assert
    assert modes == [Mode.LIGHT, Mode.DARK]


def test_season_changed_until_cached(tmp_path: Path) -> None:
    """Season changed is true until apply_all caches the season."""
    # Arrange
    theme = resolve(CONFIG, Mode.LIGHT, NOON)
    before = season_changed(tmp_path, Season.SUMMER)

    # Act
    apply_all(theme, tmp_path)

    # Assert
    assert before
    assert not season_changed(tmp_path, Season.SUMMER)
    assert season_changed(tmp_path, Season.FALL)


def test_apply_all_renders_targets(tmp_path: Path) -> None:
    """Apply all renders the theme targets into home."""
    # Arrange
    theme = resolve(CONFIG, Mode.LIGHT, NOON)

    # Act
    apply_all(theme, tmp_path)

    # Assert
    assert (
        'cursor = "#2f6690"' in (tmp_path / ".config/alacritty/theme.toml").read_text()
    )


def test_current_image_picks_the_night_frame(tmp_path: Path) -> None:
    """Current image picks the night frame after dark."""
    # Arrange
    folder = _dome(tmp_path)

    # Act
    name, image = current_image(CONFIG, tmp_path, MIDNIGHT)

    # Assert
    assert (name, image) == ("dome", folder / "1.jpg")


def test_apply_wallpaper_paints_the_current_frame(tmp_path: Path) -> None:
    """Apply wallpaper hands the current frame to the painter."""
    # Arrange
    folder = _dome(tmp_path)
    painted: list[Path] = []

    def paint(image: Path) -> bool:
        painted.append(image)
        return True

    # Act
    apply_wallpaper(CONFIG, tmp_path, NOON, tmp_path / "marker", paint)

    # Assert
    assert painted == [folder / "0.jpg"]


def test_status_reports_season_mode_and_wallpaper(tmp_path: Path) -> None:
    """Status reports season, mode, sun times and wallpaper."""
    # Arrange
    folder = _dome(tmp_path)

    # Act
    report = status(CONFIG, tmp_path, NOON, Mode.LIGHT)

    # Assert
    assert report.splitlines()[:2] == ["season    summer", "mode      light"]
    assert report.splitlines()[-1] == f"wallpaper dome: {folder / '0.jpg'}"
