"""dotfiles' own config (cfg.yml under ~/.config/otium/cfg.local.yml) and its home/**/*.tmpl renderer.

python otium_home.py            render every home/**/*.tmpl into $HOME (install.sh link)
python otium_home.py openclaw   print the OpenClaw CLI version and gateway host (install.sh node)
"""

import os
import shutil
import sys
from pathlib import Path

import yaml
from pydantic import BaseModel
from seasons.sun import Location
from seasons.targets import render, write_in_place

REPO = Path(__file__).resolve().parent
SUFFIX = ".tmpl"
# Where a file of the user's own is kept, the same folder install.sh link uses
BACKUP = Path(".local/state/otium/pre-otium")


class Fonts(BaseModel):  # noqa: D101
    display: str
    ui: str
    mono: str
    emoji: str


class Git(BaseModel):  # noqa: D101
    name: str
    email: str


class OpenClaw(BaseModel):
    """CLI version for the laptop node and the gateway host it connects to."""

    version: str
    gateway: str


class Home(BaseModel):
    """The owner's home server: every service at <service>.<domain>, with one owner account in each."""

    name: str
    domain: str
    owner: str


class Config(BaseModel):  # noqa: D101
    location: Location
    fonts: Fonts
    git: Git
    openclaw: OpenClaw
    home: Home


def _merge(base: dict[str, object], over: dict[str, object]) -> dict[str, object]:
    """Deep-merge `over` onto `base`; nested mappings merge, everything else replaces."""
    out = dict(base)
    for key, value in over.items():
        current = out.get(key)
        out[key] = (
            _merge(current, value)
            if isinstance(current, dict) and isinstance(value, dict)
            else value
        )
    return out


def load_config(repo: Path, local: Path) -> Config:
    """Product defaults from `repo` (cfg.yml) with `local` (cfg.local.yml) on top."""
    # Reason: model_validate takes the untyped YAML mapping and validates every field
    return Config.model_validate(
        _merge(
            yaml.safe_load(repo.read_text()), yaml.safe_load(local.read_text()) or {}
        )
    )


def template_values(config: Config) -> dict[str, str]:
    """cfg.yml flattened for $-templates: $lat, $git_name, $font_mono, ..."""
    values = {key: str(value) for key, value in config.location.model_dump().items()}
    values |= {f"git_{key}": value for key, value in config.git.model_dump().items()}
    values |= {f"font_{key}": value for key, value in config.fonts.model_dump().items()}
    values |= {f"home_{key}": value for key, value in config.home.model_dump().items()}
    return values


def render_home(config: Config, source: Path, home: Path) -> None:
    """Write every `source/**/*.tmpl` to the same relative path under `home`, minus the suffix; a file of the
    user's own there is kept once under `home/BACKUP`."""
    # Reason: secrets stay in the environment (template-secrets.env names them); config values win
    values = {**os.environ, **template_values(config)}
    for template in source.rglob(f"*{SUFFIX}"):
        relative = template.relative_to(source).with_suffix("")
        target, backup = home / relative, home / BACKUP / relative
        text = render(template, values)
        # Reason: writing through a symlink here would change the file it points at, such as the repo's copy
        if target.is_symlink():
            target.unlink()
        # Reason: an existing backup is the real pre-OTIUM file. Copied, not moved: the theme watcher holds the inode
        if target.exists() and not backup.exists() and target.read_text() != text:
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup)
        write_in_place(target, text)


def main() -> None:
    """Render home/, or print the OpenClaw settings, from this machine's config."""
    home = Path.home()
    config = load_config(REPO / "cfg.yml", home / ".config/otium/cfg.local.yml")
    match sys.argv[1:]:
        case []:
            render_home(config, REPO / "home", home)
        case ["openclaw"]:
            sys.stdout.write(f"{config.openclaw.version} {config.openclaw.gateway}\n")
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main()
