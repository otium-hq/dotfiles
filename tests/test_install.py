import json
import os
import re
import subprocess
from pathlib import Path

from seasons.settings import TARGETS, load_settings

REPO = Path(__file__).resolve().parent.parent


def _secret_names() -> list[str]:
    """Secret names template-secrets.env declares, so link renders without a real secret store."""
    lines = (REPO / "template-secrets.env").read_text().splitlines()
    return [
        line.split("=", 1)[0] for line in lines if line and not line.startswith("#")
    ]


def _link(home: Path) -> None:
    local = home / ".config/otium/cfg.local.yml"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text((REPO / "cfg.local.sample.yml").read_text())
    secrets = {name: "test" for name in _secret_names()}
    env = os.environ | secrets | {"HOME": str(home)}
    subprocess.run(["bash", str(REPO / "install.sh"), "link"], env=env, check=True)


def test_link_copies_home_files_with_their_modes(tmp_path: Path) -> None:
    """Link copies home files into $HOME, scripts still executable, so none point into the checkout."""
    # Arrange
    home = tmp_path

    # Act
    _link(home)

    # Assert
    config = home / ".config/i3/config"
    assert not config.is_symlink()
    assert config.read_bytes() == (REPO / "home/.config/i3/config").read_bytes()
    assert os.access(home / ".local/bin/vol", os.X_OK)
    assert not os.access(config, os.X_OK)


def test_link_replaces_an_old_symlink_without_writing_through(tmp_path: Path) -> None:
    """Link swaps a symlink from an earlier install for a copy and leaves its target alone."""
    # Arrange
    old = tmp_path / "old-checkout/.zshrc"
    old.parent.mkdir()
    old.write_text("old\n")
    (tmp_path / ".zshrc").symlink_to(old)

    # Act
    _link(tmp_path)

    # Assert
    assert not (tmp_path / ".zshrc").is_symlink()
    assert old.read_text() == "old\n"


def test_link_renders_templates_from_cfg(tmp_path: Path) -> None:
    """Link renders templates from cfg.yml instead of linking them."""
    # Arrange
    home = tmp_path

    # Act
    _link(home)

    # Assert
    gitconfig = home / ".gitconfig"
    assert not gitconfig.is_symlink()
    assert "name = Ada Lovelace" in gitconfig.read_text()
    assert not (home / ".gitconfig.tmpl").exists()


def test_link_gives_zed_a_font_its_diagrams_can_use(tmp_path: Path) -> None:
    """Zed writes the name into the picture without quotes, where no word may start with a digit.

    "Exo 2" fell back to a symbol font, and every diagram came out in Greek letters.
    """
    # Act
    _link(tmp_path)

    # Assert
    zed = json.loads((tmp_path / ".config/zed/global_settings.json").read_text())
    words = zed["mermaid_font_family"].split()
    assert words and all(re.fullmatch(r"[A-Za-z_][\w-]*", word) for word in words)


def test_link_writes_a_seasons_config_the_package_loads(tmp_path: Path) -> None:
    """Link renders ~/.config/seasons/config.toml with the local location and every target."""
    # Arrange
    home = tmp_path

    # Act
    _link(home)
    settings = load_settings(home / ".config/seasons/config.toml")

    # Assert
    assert (settings.location.lat, settings.location.lng) == (51.5, -0.1)
    assert set(settings.targets) == set(TARGETS)


def test_link_renders_home_hosts_but_never_a_secret(tmp_path: Path) -> None:
    """Link fills the home's hosts into vdirsyncer's config but leaves the password as a shell reference."""
    # Arrange
    home = tmp_path

    # Act
    _link(home)

    # Assert
    config = (home / ".config/vdirsyncer/config").read_text()
    assert 'url = "https://radicale.example.com/ada/"' in config
    assert "$LIFE_OWNER_PASSWORD" in config


def test_link_keeps_a_real_file_in_the_way(tmp_path: Path) -> None:
    """Link moves a real file aside once; a rerun over a changed copy never overwrites that backup."""
    # Arrange
    (tmp_path / ".zshrc").write_text("export TOKEN=mine\n")
    _link(tmp_path)
    # Reason: replace, don't write through; were ~/.zshrc a symlink, writing would land in the repo's .zshrc
    (tmp_path / ".zshrc").unlink()
    (tmp_path / ".zshrc").write_text("an older OTIUM copy\n")

    # Act
    _link(tmp_path)

    # Assert
    backup = tmp_path / ".local/state/otium/pre-otium/.zshrc"
    assert backup.read_text() == "export TOKEN=mine\n"
    assert (tmp_path / ".zshrc").read_bytes() == (REPO / "home/.zshrc").read_bytes()


def test_link_rerun_backs_up_nothing(tmp_path: Path) -> None:
    """A rerun recognizes its own copies and leaves pre-otium alone."""
    # Arrange
    _link(tmp_path)

    # Act
    _link(tmp_path)

    # Assert
    assert not (tmp_path / ".local/state/otium/pre-otium").exists()


def test_link_keeps_darkman_backups_out_of_its_scripts_dir(tmp_path: Path) -> None:
    """Link backs up a darkman script outside the dir darkman executes."""
    # Arrange: darkman runs every file in ~/.local/share/darkman, backups included
    scripts = tmp_path / ".local/share/darkman"
    scripts.mkdir(parents=True)
    (scripts / "theme").write_text("#!/bin/sh\necho old\n")

    # Act
    _link(tmp_path)

    # Assert
    assert sorted(p.name for p in scripts.iterdir()) == ["gsettings", "theme"]
    backup = tmp_path / ".local/state/otium/pre-otium/.local/share/darkman/theme"
    assert backup.read_text() == "#!/bin/sh\necho old\n"


def _node(home: Path, token: str) -> subprocess.CompletedProcess[str]:
    """Runs `install.sh node` with npm and openclaw stubbed to log their arguments."""
    local = home / ".config/otium/cfg.local.yml"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text((REPO / "cfg.local.sample.yml").read_text())
    bin_dir = home / "bin"
    bin_dir.mkdir()
    for tool in ("npm", "openclaw"):
        stub = bin_dir / tool
        stub.write_text(f'#!/bin/sh\necho "{tool} $*" >> "$HOME/calls.log"\n')
        stub.chmod(0o755)
    env = os.environ | {
        "HOME": str(home),
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "OPENCLAW_GATEWAY_TOKEN": token,
    }
    return subprocess.run(
        ["bash", str(REPO / "install.sh"), "node"],
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


def test_node_points_the_cli_at_the_gateway(tmp_path: Path) -> None:
    """Node install also points the CLI at the same gateway, so `openclaw agent` reaches it."""
    # Arrange
    home = tmp_path

    # Act
    _node(home, "t")

    # Assert
    calls = (home / "calls.log").read_text()
    assert "openclaw config set gateway.mode remote" in calls
    assert "openclaw config set gateway.remote.url wss://openclaw.example.com" in calls


def test_node_stops_without_the_token(tmp_path: Path) -> None:
    """Node install fails before touching anything when OPENCLAW_GATEWAY_TOKEN is empty."""
    # Arrange
    home = tmp_path

    # Act
    run = _node(home, "")

    # Assert
    assert run.returncode != 0
    assert "OPENCLAW_GATEWAY_TOKEN" in run.stderr
    assert not (home / "calls.log").exists()
