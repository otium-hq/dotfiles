from pathlib import Path

import pytest
from pydantic import ValidationError

from seasons.almanac import Season
from seasons.config import load_config

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "cfg.local.sample.yml"


def test_load_config_merges_local_over_repo() -> None:
    """Load config takes product defaults from cfg.yml and personal values from the local file."""
    # Arrange
    repo, local = ROOT / "cfg.yml", SAMPLE

    # Act
    config = load_config(repo, local)

    # Assert
    assert config.fonts.mono == "Fira Code"
    assert set(config.wallpapers) == set(Season)
    assert config.git.email == "ada@example.com"
    assert config.location.lat == 51.5
    assert config.openclaw.version == "2026.12.1"
    assert config.openclaw.gateway == "openclaw.example.com"


def test_load_config_fails_without_local(tmp_path: Path) -> None:
    """Load config fails fast when the per-machine file is missing its personal values."""
    # Arrange
    empty = tmp_path / "cfg.local.yml"
    empty.write_text("{}\n")

    # Act / Assert
    with pytest.raises(ValidationError):
        load_config(ROOT / "cfg.yml", empty)
