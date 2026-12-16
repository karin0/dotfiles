#!/bin/bash

alias cp='cp -iv'
alias mv='mv -iv'
alias ip='ip -c'

if [ -n "$KRR_PROXY" ]; then
  px_vars="$(eval echo {HTTP,HTTPS,ALL}_PROXY='\$KRR_PROXY' {http,https,all}_proxy='\$KRR_PROXY' {NO_PROXY,no_proxy}=\''localhost,127.0.0.1,10.0.0.*,192.168.*.*,terabyte.cc,dl.google.com'\')"
  alias px="$px_vars"
  alias epx='[ -n "$KRR_PROXY" ] && export '"$px_vars"
  alias unepx='unset {HTTP,HTTPS,ALL,NO}_PROXY {http,https,all,no}_proxy'
  KRR_PX=px
  unset px_vars
else
  unset KRR_PROXY
fi

alias mnt2="$KRR_SUDO"' mount -t ntfs3 -o ro,uid=$UID,gid=$GID'
alias mnt3="$KRR_SUDO"' mount -t ntfs3 -o rw,uid=$UID,gid=$GID'

alias gc='gitg commit'
alias gcm='gc -m'
alias gcam='gc -am'
alias gs='git status'
alias gsw='git switch'
alias gd='git diff'
alias ga='git add'

_reload() {
  KRR_RELOAD=1 exec ${1:-zsh}
}

alias reload='_reload "${0#-}"'

# The home directory is printed as ~ only on a terminal, since a quoted "$(pwd)" keeps the tilde
# unexpanded.
pwd() {
	local out rc line
	if [ -n "$1" ] && [[ "$1" != -* ]]; then
		out=$(realpath "$@")
	else
		out=$(command pwd "$@")
	fi
	rc=$?
	[ -n "$out" ] || return $rc
	if [ -t 1 ]; then
		while IFS= read -r line; do
			case $line in
				"$HOME") line='~' ;;
				"$HOME"/*) line="~${line#"$HOME"}" ;;
			esac
			printf '%s\n' "$line"
		done <<<"$out"
	else
		printf '%s\n' "$out"
	fi
	return $rc
}

mkcd () {
  mkdir -p -- "$1" && \
  cd -P -- "$1"
}

sva() {
  local base="${1:-.}"
  for d in '' venv .venv .vent; do
    if [ -x "$base/$d/bin/python" ]; then
      echo "$base/$d"
      . "$base/$d/bin/activate"
      return
    fi
  done
  return 1
}

pycclean() {
	find . -regex '^.*\(__pycache__\|\.py[co]\)$' -o -name .git -prune -name venv -prune -name .vent -prune
}

gtty() {
  # Detection is deferred since stdout is redirected during zinit/p10k caching.
  local tty
  tty=$(tty) || return $?
  export GPG_TTY="$tty"
  gpg-connect-agent UPDATESTARTUPTTY /bye >/dev/null
}

gtty2() {
  gtty
  gpg --clearsign < /dev/null
}
