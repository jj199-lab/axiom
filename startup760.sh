#!/usr/bin/env bash
# Explicit opt-in. Windows launches WSL on user login, never as administrator.
set -eu
dir="$(dirname "$(realpath "$0")")"
[[ "$dir" == "$HOME/AXIOM-latest" && "$dir" =~ ^/home/[a-zA-Z0-9._-]+/AXIOM-latest$ ]]
[[ "${WSL_DISTRO_NAME:-}" =~ ^[a-zA-Z0-9._-]+$ ]]
startup=$(powershell.exe -NoProfile -Command '[Environment]::GetFolderPath("Startup")' | tr -d '\r')
[[ -n "$startup" ]]
file="$(wslpath -u "$startup")/AXIOM760.cmd"
if [[ -e "$file" ]] && ! grep -q '^rem AXIOM760 managed' "$file"; then
  echo "Unrecognized startup file. Stopping."; exit 1
fi
case "${1:-}" in
  remove) rm -f "$file"; echo 'Startup disabled. Stop any open worker separately.'; exit ;;
  watch|live) ;;
  *) echo "Choose watch, live or remove"; exit 2 ;;
esac
printf '%s\r\n' '@echo off' 'rem AXIOM760 managed' 'title AXIOM 760 - leave open' \
  "wsl.exe -d $WSL_DISTRO_NAME -- bash $dir/run760.sh $1" 'pause' > "$file"
echo "Installed $1 at Windows sign-in. Start the first session manually."
