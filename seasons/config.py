"""cfg.yml merged with the per-machine cfg.local.yml, as typed models."""

from pathlib import Path

import yaml
from pydantic import BaseModel

from seasons.almanac import Season


class Location(BaseModel):  # noqa: D101
    lat: float
    lng: float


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


class Config(BaseModel):  # noqa: D101
    location: Location
    season: Season | None
    wallpapers: dict[Season, list[str]]
    fonts: Fonts
    git: Git
    openclaw: OpenClaw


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
