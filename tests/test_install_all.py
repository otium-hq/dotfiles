"""install.sh with no argument: every step, each one stopping the install when it fails."""

import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOLS = ("sudo", "yay", "git", "curl", "fc-cache", "uv", "systemctl", "npm", "openclaw")


def test_all_stops_at_a_failed_step(tmp_path: Path) -> None:
    """A failed pacman ends the install with an error; nothing after it runs."""
    # Arrange: every tool logs its call, and sudo fails as a pacman that can't install would
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in TOOLS:
        fails = '[ "$1" = pacman ] && exit 1\n' if tool == "sudo" else ""
        stub = bin_dir / tool
        stub.write_text(
            f'#!/bin/sh\necho "{tool} $*" >> "$HOME/calls.log"\n{fails}exit 0\n'
        )
        stub.chmod(0o755)
    env = os.environ | {
        "HOME": str(tmp_path),
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
    }

    # Act
    result = subprocess.run(["bash", str(REPO / "install.sh")], env=env, check=False)

    # Assert
    calls = (tmp_path / "calls.log").read_text().splitlines()
    assert result.returncode != 0
    assert [call.split()[:2] for call in calls] == [["sudo", "pacman"]]
