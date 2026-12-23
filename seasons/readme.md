# seasons

Colors your apps by the season and the time of day, and sets a wallpaper that follows the sun.

- **Season:** from the date, at meteorological starts (US: Mar 1, Jun 1, Sep 1, Dec 1). A negative latitude flips it for the southern hemisphere.
- **Light or dark:** from [darkman](https://gitlab.com/WhyNotHugo/darkman), or from the sun when darkman isn't running.
- **Wallpaper:** a frame per solar hour, from the sets in `wallpapers.toml`.

## Install

```sh
uv tool install "git+https://gitlab.com/otium-hq/dotfiles@<tag>#subdirectory=seasons"
mkdir -p ~/.config/seasons
curl -fsSL "https://gitlab.com/otium-hq/dotfiles/-/raw/<tag>/seasons/src/seasons/config.sample.toml" \
  -o ~/.config/seasons/config.toml   # then set your location and drop targets you don't use
```

## Use

```sh
theme-apply                 # theme every enabled target for the current season and mode
theme-apply dark|light      # force a mode
theme-apply wallpaper       # set the current frame (run it from a timer)
theme-apply status [--json]
theme-apply spec --json     # the versioned spec, with golden vectors, for other implementations
fetch-wallpaper <set>       # download a wallpaper set from its source
```

## Targets

Each one writes only its own file or a marked block:

| target | writes |
|---|---|
| ghostty | `~/.config/ghostty/theme` |
| rofi | `~/.config/rofi/season.rasi` |
| i3lock | `~/.cache/theme/lock-color` |
| firefox | `chrome/userChrome.css`, `chrome/userContent.css` and a block in `user.js`, per profile |
| chromium | a theme folder and `~/.config/chromium-flags.conf` |
| claude | the `theme` key in an existing `~/.claude/settings.json` |
| qutebrowser | `~/.config/qutebrowser/season.py`; source it from your `config.py` |
| zed | `~/.config/zed/themes/otium.json`, and `global_settings.json` if it's missing; a `theme` in your own `settings.json` wins |
