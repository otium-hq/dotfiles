"""Download a dynamicwallpaper.club HEIC and unpack it for theme-apply.

  fetch-wallpaper <url-or-id> [name]

Frames land in ~/.local/share/wallpapers/<name>/<i>.jpg, numbered by the
index Apple's metadata uses, and the embedded schedule is printed so it can
be turned into a `frames` entry in wallpapers.toml (in solar hours:
06:00 = sunrise, 18:00 = sunset).
"""

import base64
import logging
import plistlib
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

DEST = Path.home() / ".local/share/wallpapers"
BUCKET = "https://www.googleapis.com/download/storage/v1/b/dynamic-wallpapers-6a7ab.appspot.com/o/"
MAX_WIDTH = 3840


log = logging.getLogger("fetch-wallpaper")


def fetch(url: str) -> bytes:
    """GET `url`; only called with the https URLs built below."""
    # the site 403s Python's default User-Agent
    headers = {"User-Agent": "curl/8.10"}
    request = urllib.request.Request(url, headers=headers)  # noqa: S310
    response = urllib.request.urlopen(request, timeout=120)  # noqa: S310  # nosec B310
    with response:
        return bytes(response.read())


def wallpaper_id(arg: str) -> str:
    """The id from a dynamicwallpaper.club URL, or the id itself."""
    return arg.rstrip("/").rsplit("/", 1)[-1]


def heic_filename(page: str, wid: str) -> str | None:
    """The HEIC's file name from the storage ref embedded in the wallpaper page."""
    match = re.search(
        r'ref:"wallpapers\\u002F' + re.escape(wid) + r'\\u002F([^"]+?\.heic)"', page
    )
    return str(match.group(1)) if match else None


def set_name(filename: str) -> str:
    """Slug for the set's folder, from the HEIC file name."""
    return re.sub(r"[^a-z0-9]+", "-", Path(filename).stem.lower()).strip("-")


def frame_order(paths: list[Path]) -> list[Path]:
    """heif-dec writes f.jpg for one image, f-1.jpg..f-N.jpg for several; f-N is Apple's index N-1."""
    return sorted(paths, key=lambda p: int(p.stem.partition("-")[2] or 0))


def schedule(heic: bytes) -> list[str]:
    """Apple's embedded schedule, one line per frame, to turn into wallpapers.toml `frames`."""
    lines = []
    for kind, blob in re.findall(rb'apple_desktop:(\w+)="([A-Za-z0-9+/=]+)"', heic):
        meta = plistlib.loads(base64.b64decode(blob))
        lines.append(f"{kind.decode()}: appearance {meta.get('ap')}")
        for entry in sorted(
            meta.get("ti") or meta.get("si") or [],
            key=lambda e: e.get("t", e.get("a", 0)),
        ):
            when = (
                f"{entry['t'] * 24:05.2f}h"
                if "t" in entry
                else f"sun alt {entry['a']:.0f}°, az {entry['z']:.0f}°"
            )
            lines.append(f"  frame {entry['i']}: {when}")
    return lines


def unpack(heic: bytes, out: Path) -> int:
    """Decode every frame of `heic` into out/<i>.jpg, capped at MAX_WIDTH; returns the frame count."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in.heic"
        src.write_bytes(heic)
        subprocess.run(
            ["heif-dec", "-q", "92", str(src), str(Path(tmp) / "f.jpg")],
            check=True,
            capture_output=True,
        )
        frames = frame_order(list(Path(tmp).glob("f*.jpg")))
        for i, frame in enumerate(frames):
            resize = ["-resize", f"{MAX_WIDTH}x{MAX_WIDTH}>", "-quality", "92"]
            subprocess.run(
                ["magick", str(frame), *resize, str(out / f"{i}.jpg")], check=True
            )
    return len(frames)


def main() -> None:
    """Fetch the set named on the command line."""
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    wid = wallpaper_id(sys.argv[1])
    filename = heic_filename(
        fetch(f"https://dynamicwallpaper.club/wallpaper/{wid}").decode(), wid
    )
    if filename is None:
        sys.exit(f"fetch-wallpaper: no HEIC found for {wid}")
    name = sys.argv[2] if len(sys.argv) > 2 else set_name(filename)
    heic = fetch(
        BUCKET
        + urllib.parse.quote(f"wallpapers/{wid}/{filename}", safe="")
        + "?alt=media"
    )
    out = DEST / name
    log.info("%s: %d frames -> %s", name, unpack(heic, out), out)
    for line in schedule(heic):
        log.info("  %s", line)
