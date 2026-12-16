#!/bin/bash

. "$HERE"/path.sh

if in_path nvim; then
  export VISUAL=nvim EDITOR=nvim
elif in_path vim; then
  export VISUAL=vim EDITOR=vim
elif in_path vi; then
  export VISUAL=vi EDITOR=vi
fi

# Allow overridden by environment
# if [ ! -v KRR_PROXY ]; then
#   export KRR_PROXY=http://127.0.0.1:10807
# fi

if [ "$USER" != root ] && ! [ -v TERMUX_VERSION ] && ! [ -v MSYSTEM ] && in_path sudo; then
  KRR_SUDO='sudo'
fi

. "$HERE"/aliases.sh
. "$HERE"/opt.sh

if [ -f ~/dotsecrets/zsh/common.sh ]; then
  . ~/dotsecrets/zsh/common.sh
fi
