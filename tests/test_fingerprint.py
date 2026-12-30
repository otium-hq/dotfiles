import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
# The laptop's own /etc/pam.d/sudo; tests/fingerprint.nix boots with it too
ARCH_SUDO = (REPO / "tests/arch-pam/sudo").read_text()


def _sudo_pam(sudo: Path, gate: Path) -> None:
    env = os.environ | {"PAM_SUDO": str(sudo), "FINGER_GATE": str(gate)}
    subprocess.run(["bash", str(REPO / "fingerprint/sudo-pam.sh")], env=env, check=True)


def test_sudo_gets_the_finger_first_once_with_its_own_lines_kept(
    tmp_path: Path,
) -> None:
    """The finger gate and pam_fprintd go right under the header, once however often it runs; sudo's lines stay as they were."""
    # Arrange
    sudo = tmp_path / "pam.d/sudo"
    sudo.parent.mkdir()
    sudo.write_text(ARCH_SUDO)
    gate = tmp_path / "otium/finger-gate"

    # Act
    _sudo_pam(sudo, gate)
    _sudo_pam(sudo, gate)

    # Assert
    lines = sudo.read_text().splitlines()
    rules = [line.split() for line in lines if line and not line.startswith("#")]
    assert lines[0] == "#%PAM-1.0"
    assert rules[0] == [
        "auth",
        "[success=ignore",
        "default=1]",
        "pam_exec.so",
        "quiet",
        str(gate),
    ]
    assert rules[1] == [
        "auth",
        "sufficient",
        "pam_fprintd.so",
        "max-tries=1",
        "timeout=5",
    ]
    assert [
        line for line in lines if line in ARCH_SUDO.splitlines()
    ] == ARCH_SUDO.splitlines()
    assert sum("pam_fprintd" in line for line in lines) == 1
    assert os.access(gate, os.X_OK)
