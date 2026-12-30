# Dotfiles 🏛️

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/dotfiles?branch=main&logo=gitlab)
![](https://gitlab.com/otium-hq/dotfiles/badges/main/coverage.svg)
![](https://img.shields.io/badge/3.14.3-gray?logo=python)

## 📖 About

The OTIUM laptop: i3 on X11, ghostty, zsh, and `theme-apply`, which colors every app in the OTIUM palette. The season picks the accents, and darkman picks light (dies) or dark (nox). See the [system](../otium/readme.md).

## Install

```sh
git clone git@gitlab.com:otium-hq/dotfiles.git ~/otium-hq/dotfiles
~/otium-hq/dotfiles/install.sh        # packages, fonts, engine, home/, services
~/otium-hq/dotfiles/install.sh link   # just copy home/ again and re-render templates
~/otium-hq/dotfiles/install.sh engine # just reinstall theme-apply from seasons/
~/otium-hq/dotfiles/install.sh node   # OpenClaw node + CLI, so `openclaw agent --agent engineer` works here
```

`install.sh link` copies `home/` into `~` rather than symlinking it, so your config files never point into the checkout. Rerun `./install.sh link` after every pull, and edit `home/` in the repo, never the copies: a rerun overwrites them. A file of your own in the way is moved once to `~/.local/state/otium/pre-otium`. `theme-apply` is a regular install for the same reason, not an editable one: rerun `./install.sh engine` after a pull that changes `seasons/`.

Product defaults live in `cfg.yml` (fonts, OpenClaw). Your own values (location, git identity, your home server's name, domain and owner) go in `~/.config/otium/cfg.local.yml`; copy `cfg.local.sample.yml`. `install.sh link` renders the seasons engine's own config, `~/.config/seasons/config.toml` (location, enabled targets, wallpapers, optional season pin), from `home/.config/seasons/config.toml.tmpl`. Secrets go in `~/.secrets.env`; `template-secrets.env` lists their names. Your own shell env and aliases go in `~/.zshrc.local`, which `.zshrc` sources; Open Design's agent list goes in `~/.open-design/agents.local.json`.

### Fingerprint (opt-in)

`./install.sh fingerprint` installs fprintd, puts the reader ahead of sudo's password and enrolls a finger. sudo then waits up to 5 s for a finger, then asks for the password as before. Type the password only once its prompt shows (sudo throws away anything typed earlier), or press Ctrl-C to skip the finger. It asks for a finger only in a terminal, so cron, services and scripts go straight to the password, and it skips the finger when the lid is closed, over ssh, and for anyone with no finger enrolled. The screen lock (`otium-lock`) also opens with an enrolled finger. To undo: `sudo cp /usr/local/lib/otium/sudo.pre-otium /etc/pam.d/sudo`. `tests/fingerprint.nix` checks all of this in a VM, with the laptop's own PAM files.

## Diagrams

```mermaid
flowchart TD
    config["seasons/config.toml"]
    timer["theme-wallpaper.timer"]
    targets["ghostty · rofi · i3lock · claude · zed · firefox · chromium"]

    subgraph engine ["theme-apply"]
        season
        mode
        palettes
    end

    config -- location · targets · pin --> engine
    timer -- every 10 min --> engine
    darkman -- hook --> mode

    season --> palettes
    mode --> palettes
    palettes -- templates --> targets
    engine -- sun-synced frame --> feh
```

| | paper, ink, ANSI, urgent | accent · accent2 |
|---|---|---|
| spring | fixed per mode | verdigris · laurel |
| summer | fixed per mode | aegean · gold |
| fall | fixed per mode | umber · gold |
| winter | fixed per mode | tyrian · aegean |

### Install

```mermaid
sequenceDiagram
    actor user
    participant install.sh
    participant home as home/
    participant otium_home as otium_home.py
    participant HOME as $HOME

    user ->> install.sh: link
    install.sh ->> HOME: copy home/**
    install.sh ->> otium_home: render
    otium_home ->> home: read *.tmpl
    otium_home ->> HOME: render with cfg.yml + cfg.local.yml
```
