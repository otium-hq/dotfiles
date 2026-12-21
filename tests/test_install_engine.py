"""install.sh engine, run from a copy of the repo so a test can delete or edit the engine's source."""

import os
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _checkout(tmp_path: Path) -> Path:
    """A throwaway dotfiles checkout: install.sh plus the seasons package."""
    dotfiles = tmp_path / "dotfiles"
    dotfiles.mkdir()
    shutil.copy2(REPO / "install.sh", dotfiles)
    shutil.copytree(
        REPO / "seasons",
        dotfiles / "seasons",
        ignore=shutil.ignore_patterns(".venv", "__pycache__"),
    )
    return dotfiles


def _engine(dotfiles: Path, tools: Path) -> None:
    """Runs `install.sh engine` with uv's tool dirs under `tools`, never the real ~/.local."""
    env = os.environ | {
        "UV_TOOL_DIR": str(tools / "venvs"),
        "UV_TOOL_BIN_DIR": str(tools / "bin"),
    }
    subprocess.run(
        ["bash", str(dotfiles / "install.sh"), "engine"], env=env, check=True
    )


def test_engine_survives_its_source_going_away(tmp_path: Path) -> None:
    """theme-apply keeps working without its source, so moving the checkout can't break the desktop."""
    # Arrange
    dotfiles = _checkout(tmp_path)
    _engine(dotfiles, tmp_path / "tools")
    shutil.rmtree(dotfiles / "seasons")

    # Act
    run = subprocess.run(
        [tmp_path / "tools/bin/theme-apply", "spec", "--json"],
        check=False,
        capture_output=True,
    )

    # Assert
    assert run.returncode == 0, run.stderr


def test_engine_rerun_installs_the_edited_source(tmp_path: Path) -> None:
    """A rerun installs the source as it is now, not uv's cached build of an older one."""
    # Arrange
    dotfiles = _checkout(tmp_path)
    tools = tmp_path / "tools"
    _engine(dotfiles, tools)
    (dotfiles / "seasons/src/seasons/probe.py").write_text("")

    # Act
    _engine(dotfiles, tools)

    # Assert
    python = tools / "venvs/seasons/bin/python"
    assert (
        subprocess.run([python, "-c", "import seasons.probe"], check=False).returncode
        == 0
    )
