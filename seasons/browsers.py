"""Firefox (userChrome/userContent/user.js blocks) and Chromium (generated unpacked theme)."""

import json
from pathlib import Path

from seasons.targets import render, replace_block, write_in_place
from seasons.theme import Theme

BROWSERS = Path(__file__).resolve().parent.parent / "browsers"
CHROMIUM_THEME = ".local/share/theme/chromium"


def apply_firefox(theme: Theme, home: Path) -> None:
    """Theme every dev-edition profile; both modes go in, Firefox follows darkman live."""
    values = theme.both_modes()
    for profile in (home / ".mozilla/firefox").glob("*dev-edition*"):
        for name in ("userChrome.css", "userContent.css"):
            replace_block(
                profile / "chrome" / name, render(BROWSERS / "firefox" / name, values)
            )
        replace_block(profile / "user.js", (BROWSERS / "firefox/user.js").read_text())


def apply_chromium(theme: Theme, home: Path) -> None:
    """Unpacked theme loaded via chromium-flags.conf.

    Chromium themes hold one palette, so a mode switch shows after a Chromium restart.
    Tab strip on bg (bg_hl in light), toolbar on bg_alt, address field on bg.
    """
    colors = theme.colors.model_dump()

    def rgb(key: str) -> list[int]:
        return [int(colors[key][i : i + 2], 16) for i in (1, 3, 5)]

    frame = rgb("bg_hl" if theme.mode == "light" else "bg")
    palette = {
        "frame": frame, "frame_inactive": frame, "frame_incognito": frame, "frame_incognito_inactive": frame,
        "toolbar": rgb("bg_alt"), "toolbar_text": rgb("fg"), "toolbar_button_icon": rgb("fg"),
        "tab_text": rgb("fg"), "tab_background_text": rgb("fg_dim"), "tab_background_text_inactive": rgb("fg_dim"),
        "bookmark_text": rgb("fg"), "omnibox_background": rgb("bg"), "omnibox_text": rgb("fg"),
        "ntp_background": rgb("bg"), "ntp_text": rgb("fg"), "ntp_link": rgb("accent"),
        "button_background": [0, 0, 0, 0],
    }  # fmt: skip
    # Reason: Chromium only rebuilds its cached theme pack when the version changes.
    version = (
        f"1.{sum(sum(v) * (i + 1) for i, v in enumerate(palette.values())) % 65535}"
    )
    manifest = {
        "manifest_version": 3,
        "name": f"OTIUM {theme.season}",
        "version": version,
        "theme": {"colors": palette},
    }
    folder = home / CHROMIUM_THEME
    write_in_place(folder / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    flags = render(
        BROWSERS / "chromium/chromium-flags.conf", {"theme_dir": str(folder)}
    )
    write_in_place(home / ".config/chromium-flags.conf", flags)
