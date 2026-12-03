from pathlib import Path

from seasons.config import Config
from seasons.home import render_home

CONFIG = Config(
    location={"lat": 1.5, "lng": -2.5},
    season=None,
    wallpapers={},
    fonts={"display": "D", "ui": "U", "mono": "M", "emoji": "E"},
    git={"name": "n", "email": "e@x"},
    openclaw={"version": "1", "gateway": "g"},
)


def test_render_home_fills_templates_and_drops_suffix(tmp_path: Path) -> None:
    """Render home fills templates and drops suffix."""
    # Arrange
    source, home = tmp_path / "repo", tmp_path / "home"
    (source / ".config/darkman").mkdir(parents=True)
    (source / ".config/darkman/config.yaml.tmpl").write_text("lat: $lat\nlng: $lng\n")
    (source / ".vimrc").write_text("set nu\n")

    # Act
    render_home(CONFIG, source, home)

    # Assert
    assert (home / ".config/darkman/config.yaml").read_text() == "lat: 1.5\nlng: -2.5\n"
    assert not (home / ".vimrc").exists()
