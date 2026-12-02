"""The resolved theme: one season, one mode, and that season's whole palette."""

from pydantic import BaseModel

from seasons.almanac import Mode, Season
from seasons.palette import Colors, Palette


class Theme(BaseModel):  # noqa: D101
    season: Season
    mode: Mode
    palette: Palette

    @property
    def colors(self) -> Colors:
        """Colors for the active mode."""
        return self.palette.for_mode(self.mode)

    def values(self) -> dict[str, str]:
        """Template variables: active colors plus $season and $mode."""
        values = {key: str(value) for key, value in self.colors.model_dump().items()}
        return values | {"season": str(self.season), "mode": str(self.mode)}

    def both_modes(self) -> dict[str, str]:
        """Template variables for targets that carry both modes ($dark_bg, $light_bg, ...)."""
        values: dict[str, str] = {"season": str(self.season)}
        for mode in Mode:
            colors = self.palette.for_mode(mode).model_dump()
            values |= {f"{mode}_{key}": str(value) for key, value in colors.items()}
        return values
