#!/usr/bin/env bash
# OTIUM laptop: packages, fonts, the theme engine, then home/ into $HOME.
#   ./install.sh        everything (Arch: pacman + yay)
#   ./install.sh link   only copy home/ and render its templates; touches nothing outside $HOME
#   ./install.sh engine only (re)install theme-apply from seasons/
#   ./install.sh node   only the OpenClaw node service
#   ./install.sh fingerprint  opt-in: sudo and the screen lock take a finger (fingerprint/), then enroll one
set -euo pipefail

DOTFILES="$(cd "$(dirname "$0")" && pwd)"
FONTS_URL="https://github.com/google/fonts/raw/main/ofl"
PACKAGES=(
  i3lock xss-lock picom ghostty rofi rofi-emoji feh redshift darkman xorg-xrandr xorg-xev
  network-manager-applet zsh tmux vim gomuks jellyfin-mpv-shim mpv-shim-default-shaders git uv libheif imagemagick
  firefox-developer-edition chromium zed khal vdirsyncer khard
)
AUR_PACKAGES=(i3-gaps-rounded-git ttf-twemoji iamb-bin jfsh)

packages() {
  sudo pacman -S --needed --noconfirm "${PACKAGES[@]}"
  yay -S --needed --noconfirm "${AUR_PACKAGES[@]}"
  [[ -d "$HOME/.oh-my-zsh" ]] || git clone --depth 1 https://github.com/ohmyzsh/ohmyzsh.git "$HOME/.oh-my-zsh"
}

fonts() {
  local dir="$HOME/.local/share/fonts/otium"
  mkdir -p "$dir"
  for file in "fraunces/Fraunces[SOFT,WONK,opsz,wght].ttf" "fraunces/Fraunces-Italic[SOFT,WONK,opsz,wght].ttf" \
    "exo2/Exo2[wght].ttf" "exo2/Exo2-Italic[wght].ttf" "firacode/FiraCode[wght].ttf"; do
    local url="$FONTS_URL/${file//\[/%5B}"
    curl -fsSL -o "$dir/$(basename "$file")" "${url//\]/%5D}"
  done
  fc-cache -f
}

engine() {
  # --force: replaces a theme-apply that some other install put in ~/.local/bin
  # Reason: not --editable, so theme-apply survives the checkout moving; --reinstall-package
  # because uv otherwise reuses its cached build of seasons until pyproject.toml changes
  uv tool install --force --reinstall-package seasons "$DOTFILES/seasons"
}

# Copy every file under home/ except *.tmpl, mode kept; copies, so nothing in $HOME points into the checkout.
# A real file in the way is kept once under ~/.local/state/otium/pre-otium (not next to it: darkman runs every file in its scripts dir).
link() {
  local source target backup
  while IFS= read -r -d '' source; do
    target="$HOME/${source#"$DOTFILES/home/"}"
    backup="$HOME/.local/state/otium/pre-otium/${source#"$DOTFILES/home/"}"
    mkdir -p "$(dirname "$target")"
    # Reason: an existing backup is the real pre-OTIUM file, and a file equal to ours is our own copy; neither gets backed up
    if [[ -e "$target" && ! -L "$target" && ! -e "$backup" ]] && ! cmp -s "$source" "$target"; then
      mkdir -p "$(dirname "$backup")"
      mv "$target" "$backup"
    fi
    # Reason: --remove-destination unlinks an old symlink instead of writing through it onto the file it points at
    cp --remove-destination --preserve=mode "$source" "$target"
  done < <(find "$DOTFILES/home" -type f ! -name '*.tmpl' -print0)
  uv run --quiet --project "$DOTFILES" python "$DOTFILES/otium_home.py"
}

services() {
  systemctl --user daemon-reload
  systemctl --user enable --now darkman.service theme-wallpaper.timer
  "$HOME/.local/bin/theme-apply"
}

# OpenClaw node: the gateway's engineer agent runs commands in local repos, and the CLI talks to the same gateway.
openclaw_node() {
  local version gateway
  [ -n "${OPENCLAW_GATEWAY_TOKEN:-}" ] || { echo "OPENCLAW_GATEWAY_TOKEN is unset or empty; export it first" >&2; return 1; }
  read -r version gateway < <(uv run --quiet --project "$DOTFILES" python "$DOTFILES/otium_home.py" openclaw)
  npm install -g "openclaw@$version"
  openclaw node install --host "$gateway" --port 443 --tls --display-name laptop --auth-from-env --force
  openclaw config set gateway.mode remote
  openclaw config set gateway.remote.url "wss://$gateway"
}

# Opt-in, never part of all: changes /etc/pam.d/sudo. Undo: sudo cp /usr/local/lib/otium/sudo.pre-otium /etc/pam.d/sudo
fingerprint() {
  sudo pacman -S --needed --noconfirm fprintd
  sudo bash "$DOTFILES/fingerprint/sudo-pam.sh"
  # Reason: as root, so fprintd's enroll check needs no polkit agent in this terminal
  grep -q '^ - #' <<< "$(fprintd-list "$USER")" || sudo fprintd-enroll "$USER"
}

case "${1:-all}" in
  link) link ;;
  engine) engine ;;
  node) openclaw_node ;;
  fingerprint) fingerprint ;;
  # Reason: ; not &&, since bash ignores set -e inside a function called on the left of &&
  all) packages; fonts; engine; link; services; openclaw_node ;;
  *) echo "usage: $0 [all|link|engine|node|fingerprint]" >&2 && exit 2 ;;
esac
