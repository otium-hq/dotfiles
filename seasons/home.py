"""Render home/**/*.tmpl into $HOME with values from cfg.yml; install.sh links everything else."""

from pathlib import Path

from seasons.config import Config
from seasons.targets import render, write_in_place

SUFFIX = ".tmpl"


def template_values(config: Config) -> dict[str, str]:
    """cfg.yml flattened for $-templates: $lat, $git_name, $font_mono, ..."""
    values = {key: str(value) for key, value in config.location.model_dump().items()}
    values |= {f"git_{key}": value for key, value in config.git.model_dump().items()}
    values |= {f"font_{key}": value for key, value in config.fonts.model_dump().items()}
    return values


def render_home(config: Config, source: Path, home: Path) -> None:
    """Write every `source/**/*.tmpl` to the same relative path under `home`, minus the suffix."""
    values = template_values(config)
    for template in source.rglob(f"*{SUFFIX}"):
        target = home / template.relative_to(source).with_suffix("")
        write_in_place(target, render(template, values))
