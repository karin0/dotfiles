export PATH="$HOME/bin:$HOME/dotsecrets/bin:$HOME/dotfiles/bin:$HOME/.cargo/bin:$HOME/.venv/bin:$HOME/.local/bin:$HOME/.local/share/pnpm/bin:$PATH"
# Arch's /etc/profile adds its Perl script directories, which hold exiftool, in login shells alone.
for dir in /usr/bin/site_perl /usr/bin/vendor_perl /usr/bin/core_perl; do
    [ -d "$dir" ] && PATH="$PATH:$dir"
done
