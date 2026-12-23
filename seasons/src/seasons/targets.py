"""Theme targets outside the browsers: terminal, launcher, lock screen, Claude Code, qutebrowser, Zed."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from string import Template

from seasons.theme import Theme

TEMPLATES = Path(__file__).resolve().parent / "templates"
BEGIN, END = "/* >>> theme-apply */", "/* <<< theme-apply */"


def render(template: Path, values: dict[str, str]) -> str:
    """Fill a $-template; a missing key is an error, not a silent blank."""
    return Template(template.read_text()).substitute(values)


def write_in_place(path: Path, text: str) -> None:
    """Truncate-and-write so the inode survives (the theme watcher keeps working)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == text:
        return
    with path.open("w") as file:
        file.write(text)


def replace_block(path: Path, block: str) -> None:
    """Own only the marked block in a file the user may also edit."""
    text = path.read_text() if path.exists() else ""
    if BEGIN in text:
        head, rest = text.split(BEGIN, 1)
        tail = rest.split(END, 1)[1] if END in rest else "\n"
    else:
        head, tail = text.rstrip("\n") + "\n\n" if text else "", "\n"
    write_in_place(path, f"{head}{BEGIN}\n{block}{END}{tail}")


def apply_ghostty(theme: Theme, home: Path) -> None:
    """Write the theme and reload a running Ghostty (it can't watch configs)."""
    write_in_place(
        home / ".config/ghostty/theme",
        render(TEMPLATES / "ghostty.theme", theme.values()),
    )
    # Reason: Ghostty needs a pgrep first; without one the D-Bus call is a silent no-op.
    running = subprocess.run(
        ["pgrep", "-x", "ghostty"], capture_output=True, check=False
    )
    if running.returncode == 0:
        subprocess.run(
            [
                "gdbus",
                "call",
                "--session",
                "--dest",
                "com.mitchellh.ghostty",
                "--object-path",
                "/com/mitchellh/ghostty",
                "--method",
                "org.gtk.Actions.Activate",
                "reload-config",
                "[]",
                "{}",
            ],
            capture_output=True,
            check=False,
        )


def apply_rofi(theme: Theme, home: Path) -> None:  # noqa: D103
    write_in_place(
        home / ".config/rofi/season.rasi",
        render(TEMPLATES / "rofi.rasi", theme.values()),
    )


def apply_lock(theme: Theme, home: Path) -> None:
    """Bare hex for i3lock -c."""
    write_in_place(home / ".cache/theme/lock-color", theme.colors.bg.lstrip("#") + "\n")


def apply_claude(theme: Theme, home: Path) -> None:
    """Point Claude Code at its *-ansi theme so it draws with the terminal's palette."""
    path = home / ".claude/settings.json"
    if not path.exists():
        return
    settings = json.loads(path.read_text())
    wanted = f"{theme.mode}-ansi"
    if settings.get("theme") == wanted:
        return
    settings["theme"] = wanted
    # Reason: Claude Code may read settings.json at any moment, so swap it in atomically.
    # Reason: two darkman hooks can run theme-apply at once, so give each its own temp file.
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as file:
            file.write(json.dumps(settings, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def write_qutebrowser(theme: Theme, home: Path) -> None:
    """Write season.py; config.py (linked from home/) sources it."""
    path = home / ".config/qutebrowser/season.py"
    write_in_place(path, render(TEMPLATES / "qutebrowser.py", theme.values()))


def apply_qutebrowser(theme: Theme, home: Path) -> None:
    """Write season.py and re-source it in a running qutebrowser."""
    write_qutebrowser(theme, home)
    # Reason: with no qutebrowser running, `qutebrowser :config-source` would open a window.
    running = subprocess.run(
        ["pgrep", "-x", "qutebrowser"], capture_output=True, check=False
    )
    if running.returncode == 0:
        subprocess.run(
            ["qutebrowser", ":config-source"], capture_output=True, check=False
        )


def apply_zed(theme: Theme, home: Path) -> None:
    """Rewrite the one OTIUM theme; a running Zed reloads it by itself."""
    config = home / ".config/zed"
    write_in_place(
        config / "themes/otium.json", render(TEMPLATES / "zed.json", theme.values())
    )
    # Reason: Zed layers settings.json over this file, so the user's own theme still wins.
    settings = config / "global_settings.json"
    if not settings.exists():
        write_in_place(settings, '{"theme": "OTIUM"}\n')
