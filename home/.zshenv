# Every zsh, interactive or not (darkman hooks and systemd units find theme-apply here).
export PATH="$HOME/.local/bin:$HOME/bin:$PATH"

# Secrets: names in the dotfiles' template-secrets.env, values in ~/.secrets.env (never committed).
if [ -f "$HOME/.secrets.env" ]; then
  set -a
  . "$HOME/.secrets.env"
  set +a
fi
