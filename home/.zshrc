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
export LANGSMITH_TRACING=true
export LANGSMITH_ENDPOINT="https://api.smith.langchain.com"
export LANGSMITH_PROJECT="fullstack-energy"
export PLAID_ENV=production

# oh-my-zsh, with the OTIUM prompt from ~/.config/zsh/themes
export ZSH="$HOME/.oh-my-zsh"
ZSH_CUSTOM="$HOME/.config/zsh"
ZSH_THEME="otium"
plugins=(git)
source "$ZSH/oh-my-zsh.sh"

alias play='setsid -f mpv --no-terminal'

# Preview a markdown file (PlantUML rendered) in qutebrowser via markdown-proxy.
mp() {
  local f=${1:a}
  [[ -f $f ]] || { echo "usage: mp FILE.md" >&2; return 2 }
  if ! curl -s -o /dev/null http://127.0.0.1:9080/; then
    setsid -f ~/go/bin/markdown-proxy -plantuml-server http://127.0.0.1:8123/plantuml >/dev/null 2>&1
    sleep 0.5
  fi
  setsid -f qutebrowser --target window "http://127.0.0.1:9080/local$f" >/dev/null 2>&1
}

[[ -f /usr/share/nvm/init-nvm.sh ]] && source /usr/share/nvm/init-nvm.sh

autoload -U +X bashcompinit && bashcompinit
command -v terraform >/dev/null && complete -o nospace -C "$(command -v terraform)" terraform
[[ -f ~/.sway-complete.zsh ]] && source ~/.sway-complete.zsh
[[ -f ~/.cache/@asyncapi/cli/autocomplete/zsh_setup ]] && source ~/.cache/@asyncapi/cli/autocomplete/zsh_setup
