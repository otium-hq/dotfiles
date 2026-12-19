import subprocess
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_seasons_builds_alone_with_its_data_and_clis(tmp_path: Path) -> None:
    """The seasons subdirectory builds a wheel on its own, carrying palettes, templates, sets and CLIs."""
    # Arrange
    out = tmp_path / "dist"

    # Act
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(out), str(REPO / "seasons")],
        check=True,
        capture_output=True,
    )
    wheel = zipfile.ZipFile(next(out.glob("seasons-*.whl")))
    names = wheel.namelist()
    entry_points = next(n for n in names if n.endswith("entry_points.txt"))

    # Assert
    assert "seasons/palettes/winter.toml" in names
    assert "seasons/templates/ghostty.theme" in names
    assert "seasons/wallpapers.toml" in names
    assert "seasons/templates/firefox/userChrome.css" in names
    assert "seasons/config.sample.toml" in names
    assert not {"seasons/config.py", "seasons/home.py"} & set(names)
    assert "theme-apply = seasons.main:main" in wheel.read(entry_points).decode()
