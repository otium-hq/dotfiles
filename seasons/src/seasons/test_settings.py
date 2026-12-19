from pathlib import Path

import pytest
from pydantic import ValidationError

from seasons.settings import SAMPLE, load_settings


def test_load_settings_reads_the_shipped_sample() -> None:
    """The sample config shipped with the package loads: a neutral city, every target on."""
    # Arrange
    path = SAMPLE

    # Act
    settings = load_settings(path)

    # Assert
    assert (settings.location.lat, settings.season) == (48.86, None)
    assert "ghostty" in settings.targets


def test_load_settings_refuses_an_unknown_target(tmp_path: Path) -> None:
    """A misspelled target fails at load, not silently at apply."""
    # Arrange
    path = tmp_path / "config.toml"
    path.write_text(
        'targets = ["alacrity"]\n[location]\nlat = 1.0\nlng = 2.0\n[wallpapers]\n'
    )

    # Act / Assert
    with pytest.raises(ValidationError):
        load_settings(path)
