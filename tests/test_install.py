import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _link(home: Path) -> None:
    local = home / ".config/otium/cfg.local.yml"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text((REPO / "cfg.local.sample.yml").read_text())
    env = os.environ | {"HOME": str(home)}
    subprocess.run(["bash", str(REPO / "install.sh"), "link"], env=env, check=True)


def test_link_symlinks_home_files(tmp_path: Path) -> None:
    """Link symlinks home files into $HOME."""
    # Arrange
    home = tmp_path

    # Act
    _link(home)

    # Assert
    assert (home / ".config/i3/config").resolve() == REPO / "home/.config/i3/config"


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


def test_link_keeps_a_real_file_in_the_way(tmp_path: Path) -> None:
    """Link moves a real file aside instead of overwriting it."""
    # Arrange
    (tmp_path / ".zshrc").write_text("export TOKEN=mine\n")

    # Act
    _link(tmp_path)

    # Assert
    assert (tmp_path / ".zshrc.pre-otium").read_text() == "export TOKEN=mine\n"
    assert (tmp_path / ".zshrc").is_symlink()
