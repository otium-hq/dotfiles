# Every zsh, interactive or not (darkman hooks and systemd units find theme-apply here).
export PATH="$HOME/.local/bin:$HOME/bin:$PATH"

# Secrets: names in the dotfiles' template-secrets.env, values in ~/.secrets.env (never committed).
if [ -f "$HOME/.secrets.env" ]; then
  set -a
  . "$HOME/.secrets.env"
  set +a
fi

# Home Assistant CLI: the server comes from cfg.local.yml (shell.zsh), the token reuses the secret's shell name
[ -f "$HOME/.config/otium/shell.zsh" ] && . "$HOME/.config/otium/shell.zsh"
export HASS_TOKEN="$HOME_ASSISTANT_TOKEN"

# hastty reads HA_URL/HA_TOKEN; alias to the hass-cli names above
export HA_URL="$HASS_SERVER"
export HA_TOKEN="$HASS_TOKEN"
