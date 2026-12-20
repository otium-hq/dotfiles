# Dotfiles 🏛️

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/dotfiles?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/dotfiles/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

The OTIUM laptop: i3 on X11, ghostty, zsh, and `theme-apply`, which colors every app in the OTIUM palette. The season picks the accents, and darkman picks light (dies) or dark (nox). See the [system](../otium/readme.md).

## Install

```sh
git clone git@gitlab.com:otium-hq/dotfiles.git ~/otium-hq/dotfiles
~/otium-hq/dotfiles/install.sh        # packages, fonts, engine, links, services
~/otium-hq/dotfiles/install.sh link   # just relink home/ and re-render templates
~/otium-hq/dotfiles/install.sh node   # OpenClaw node + CLI, so `openclaw agent --agent engineer` works here
```

Product defaults live in `cfg.yml` (fonts, OpenClaw). Your own values (location, git identity, your home server's name, domain and owner) go in `~/.config/otium/cfg.local.yml`; copy `cfg.local.sample.yml`. `install.sh link` renders the seasons engine's own config, `~/.config/seasons/config.toml` (location, enabled targets, wallpapers, optional season pin), from `home/.config/seasons/config.toml.tmpl`. Secrets go in `~/.secrets.env`; `template-secrets.env` lists their names. Your own shell env and aliases go in `~/.zshrc.local`, which `.zshrc` sources; Open Design's agent list goes in `~/.open-design/agents.local.json`.

## Diagrams

```plantuml
rectangle config as "seasons/config.toml"
rectangle darkman
rectangle timer as "theme-wallpaper.timer"
rectangle engine as "theme-apply" {
    rectangle season
    rectangle mode
    collections palettes
}
collections targets as "ghostty · rofi · i3lock · claude · qutebrowser · firefox · chromium"
rectangle feh

config -d-> engine: location · targets · pin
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
participant otium_home as "otium_home.py"
participant HOME as "$HOME"

user -> install.sh: link
install.sh -> HOME: symlink home/**
install.sh -> otium_home: render
otium_home -> home: read *.tmpl
otium_home -> HOME: render with cfg.yml + cfg.local.yml
```
