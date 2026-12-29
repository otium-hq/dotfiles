# Interactive zsh. PATH and secrets load in .zshenv.

export PATH="$HOME/.yarn/bin:$HOME/.npm-global/bin:$HOME/go/bin:$HOME/.bun/bin:$PATH"
export ANDROID_HOME="$HOME/Android/Sdk"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/tools:$PATH"
export PNPM_HOME="$HOME/.local/share/pnpm"
case ":$PATH:" in
  *":$PNPM_HOME:"*) ;;
  *) export PATH="$PNPM_HOME:$PATH" ;;
esac

export ENV=local
export EDITOR=vim
export BROWSER=firefox-developer-edition
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk
export OPENSSL_LIB_DIR=/usr/lib
export PIPENV_VENV_IN_PROJECT=1

# oh-my-zsh, with the OTIUM prompt from ~/.config/zsh/themes
export ZSH="$HOME/.oh-my-zsh"
ZSH_CUSTOM="$HOME/.config/zsh"
ZSH_THEME="otium"
plugins=(git)
source "$ZSH/oh-my-zsh.sh"

alias play='setsid -f mpv --no-terminal'

[[ -f /usr/share/nvm/init-nvm.sh ]] && source /usr/share/nvm/init-nvm.sh

autoload -U +X bashcompinit && bashcompinit
command -v terraform >/dev/null && complete -o nospace -C "$(command -v terraform)" terraform
[[ -f ~/.sway-complete.zsh ]] && source ~/.sway-complete.zsh
[[ -f ~/.cache/@asyncapi/cli/autocomplete/zsh_setup ]] && source ~/.cache/@asyncapi/cli/autocomplete/zsh_setup

# This machine's own env and aliases (agent sessions, other projects' settings); never committed
[[ -f ~/.zshrc.local ]] && source ~/.zshrc.local
