from pathlib import Path

import pytest
from pydantic import ValidationError

from otium_home import Config, load_config, render_home

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "cfg.local.sample.yml"
CONFIG = Config(
    location={"lat": 1.5, "lng": -2.5},
    fonts={"display": "D", "ui": "U", "mono": "M", "emoji": "E"},
    git={"name": "n", "email": "e@x"},
    openclaw={"version": "1", "gateway": "g"},
    home={"name": "h", "domain": "h.example", "owner": "o"},
)


def test_load_config_merges_local_over_repo() -> None:
    """Load config takes product defaults from cfg.yml and personal values from the local file."""
    # Arrange
    repo, local = ROOT / "cfg.yml", SAMPLE

    # Act
    config = load_config(repo, local)

    # Assert
    assert config.fonts.mono == "Fira Code"
    assert config.git.email == "ada@example.com"
    assert config.location.lat == 51.5
    assert config.openclaw.version == "2026.12.1"
    assert config.openclaw.gateway == "openclaw.example.com"
    assert config.home.domain == "example.com"


def test_load_config_fails_without_local(tmp_path: Path) -> None:
    """Load config fails fast when the per-machine file is missing its personal values."""
    # Arrange
    empty = tmp_path / "cfg.local.yml"
    empty.write_text("{}\n")

    # Act / Assert
    with pytest.raises(ValidationError):
        load_config(ROOT / "cfg.yml", empty)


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


def test_render_home_replaces_a_symlink_at_the_target(tmp_path: Path) -> None:
    """Render home swaps a symlink at a template's target for the rendered file, leaving the link's file alone."""
    # Arrange
    source, home = tmp_path / "repo", tmp_path / "home"
    (source / ".config/ntfy").mkdir(parents=True)
    (source / ".config/ntfy/client.yml.tmpl").write_text("lat: $lat\n")
    linked = tmp_path / "linked.yml"
    (home / ".config/ntfy").mkdir(parents=True)
    (home / ".config/ntfy/client.yml").symlink_to(linked)

    # Act
    render_home(CONFIG, source, home)

    # Assert
    target = home / ".config/ntfy/client.yml"
    assert not target.is_symlink()
    assert target.read_text() == "lat: 1.5\n"
    assert not linked.exists()


def test_render_home_keeps_a_real_file_in_the_way(tmp_path: Path) -> None:
    """Render home keeps a file of the user's own once before writing over it; a rerun never overwrites that copy."""
    # Arrange
    source, home = tmp_path / "repo", tmp_path / "home"
    source.mkdir()
    (source / ".gitconfig.tmpl").write_text("lat: $lat\n")
    home.mkdir()
    (home / ".gitconfig").write_text("[user]\n  name = mine\n")
    render_home(CONFIG, source, home)
    (home / ".gitconfig").write_text("an older OTIUM render\n")

    # Act
    render_home(CONFIG, source, home)

    # Assert
    backup = home / ".local/state/otium/pre-otium/.gitconfig"
    assert backup.read_text() == "[user]\n  name = mine\n"
    assert (home / ".gitconfig").read_text() == "lat: 1.5\n"


def test_render_home_fills_config_and_secret_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Render home fills config values and reads secrets from the environment."""
    # Arrange
    source, home = tmp_path / "repo", tmp_path / "home"
    (source / ".config/app").mkdir(parents=True)
    (source / ".config/app/settings.tmpl").write_text(
        "server=https://$home_domain\ntoken=$APP_TOKEN\n"
    )
    monkeypatch.setenv("APP_TOKEN", "secret")

    # Act
    render_home(CONFIG, source, home)

    # Assert
    assert (
        home / ".config/app/settings"
    ).read_text() == "server=https://h.example\ntoken=secret\n"
