#!/usr/bin/env bash
# OTIUM laptop: packages, fonts, the theme engine, then home/ into $HOME.
#   ./install.sh        everything (Arch: pacman + yay)
#   ./install.sh link   only link home/ and render its templates; touches nothing outside $HOME
#   ./install.sh node   only the OpenClaw node service
set -euo pipefail

DOTFILES="$(cd "$(dirname "$0")" && pwd)"
FONTS_URL="https://github.com/google/fonts/raw/main/ofl"
PACKAGES=(
  i3lock xss-lock picom alacritty rofi rofi-emoji feh redshift darkman xorg-xrandr xorg-xev
  network-manager-applet zsh tmux vim git uv ttf-fira-code libheif imagemagick
  firefox-developer-edition chromium qutebrowser
)
AUR_PACKAGES=(i3-gaps-rounded-git ttf-twemoji)

packages() {
  sudo pacman -S --needed --noconfirm "${PACKAGES[@]}"
  yay -S --needed --noconfirm "${AUR_PACKAGES[@]}"
  [[ -d "$HOME/.oh-my-zsh" ]] || git clone --depth 1 https://github.com/ohmyzsh/ohmyzsh.git "$HOME/.oh-my-zsh"
}

fonts() {
  local dir="$HOME/.local/share/fonts/otium"
  mkdir -p "$dir"
  for file in "fraunces/Fraunces[SOFT,WONK,opsz,wght].ttf" "fraunces/Fraunces-Italic[SOFT,WONK,opsz,wght].ttf" \
    "spacegrotesk/SpaceGrotesk[wght].ttf"; do
    local url="$FONTS_URL/${file//\[/%5B}"
    curl -fsSL -o "$dir/$(basename "$file")" "${url//\]/%5D}"
  done
  fc-cache -f
}

engine() {
  # --force: replaces a theme-apply that some other install put in ~/.local/bin
  uv tool install --force --editable "$DOTFILES"
}

# Symlink every file under home/ except *.tmpl; a real file in the way is kept as <name>.pre-otium.
link() {
  local source target
  while IFS= read -r -d '' source; do
    target="$HOME/${source#"$DOTFILES/home/"}"
    mkdir -p "$(dirname "$target")"
    if [[ -e "$target" && ! -L "$target" ]]; then
      mv "$target" "$target.pre-otium"
    fi
    ln -sfn "$source" "$target"
  done < <(find "$DOTFILES/home" -type f ! -name '*.tmpl' -print0)
  uv run --quiet --project "$DOTFILES" theme-apply home
}

services() {
  systemctl --user daemon-reload
  systemctl --user enable --now darkman.service theme-wallpaper.timer
  "$HOME/.local/bin/theme-apply"
}

# OpenClaw node: the gateway's engineer agent runs commands in local repos. Needs OPENCLAW_GATEWAY_TOKEN.
openclaw_node() {
  local version gateway
  read -r version gateway < <(uv run --quiet --project "$DOTFILES" python -c "
from pathlib import Path
from seasons.config import load_config
c = load_config(Path('$DOTFILES/cfg.yml'), Path.home() / '.config/otium/cfg.local.yml').openclaw
print(c.version, c.gateway)")
  npm install -g "openclaw@$version"
  openclaw node install --host "$gateway" --port 443 --tls --display-name laptop --auth-from-env --force
}

case "${1:-all}" in
  link) link ;;
  node) openclaw_node ;;
  all) packages && fonts && engine && link && services && openclaw_node ;;
  *) echo "usage: $0 [all|link|node]" >&2 && exit 2 ;;
esac
