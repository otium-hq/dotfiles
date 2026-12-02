# Dotfiles 🏛️

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/dotfiles?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/dotfiles/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

The OTIUM laptop: i3 on X11, alacritty, zsh, and `theme-apply`, which colors every app in the OTIUM palette. The season picks the accents, and darkman picks light (dies) or dark (nox). See the [system](../otium/readme.md).

## Install

```sh
git clone git@gitlab.com:otium-hq/dotfiles.git ~/otium-hq/dotfiles
~/otium-hq/dotfiles/install.sh        # packages, fonts, engine, links, services
~/otium-hq/dotfiles/install.sh link   # just relink home/ and re-render templates
```

Product defaults live in `cfg.yml`: season override, wallpapers and fonts. Your own values (location, git identity) go in `~/.config/otium/cfg.local.yml`; copy `cfg.local.sample.yml`. Secrets go in `~/.secrets.env`; `template-secrets.env` lists their names.

## Diagrams

```plantuml
rectangle cfg.yml
rectangle cfg.local.yml
rectangle darkman
rectangle timer as "wallpaper.timer"
rectangle engine as "theme-apply" {
    rectangle season
    rectangle mode
    collections palettes
}
collections targets as "alacritty · rofi · i3lock · claude · qutebrowser · firefox · chromium"
rectangle feh

cfg.yml -d-> season: override
cfg.local.yml -d-> engine: location
darkman -d-> mode: hook
timer -d-> engine: every 10 min
season -r-> palettes
mode -r-> palettes
palettes -d-> targets: templates
engine -d-> feh: sun-synced frame
```

| | paper, ink, ANSI, urgent | accent · accent2 |
|---|---|---|
| spring | fixed per mode | verdigris · laurel |
| summer | fixed per mode | aegean · gold |
| fall | fixed per mode | umber · gold |
| winter | fixed per mode | tyrian · aegean |

### Install

```plantuml
actor user
participant install.sh
participant home as "home/"
participant engine as "theme-apply"
participant HOME as "$HOME"

user -> install.sh: link
install.sh -> HOME: symlink home/**
install.sh -> engine: home
engine -> home: read *.tmpl
engine -> HOME: render with cfg.yml + cfg.local.yml
```
