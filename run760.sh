#!/usr/bin/env bash
# Keep one foreground WSL client attached. No profile scripts or wallet export.
set -eu
umask 077
cd "$(dirname "$(realpath "$0")")"
source "$HOME/AXIOM/.venv312/bin/activate"
export NO_COLOR=1
if command -v powershell.exe >/dev/null; then export AXIOM_WINDOWS_USER="$(powershell.exe -NoProfile -Command '$env:USERNAME' | tr -d '\r')"; fi
case "${1:-preview}" in
  preview) python -m unittest -v test_continuous760 && exec python -u continuous760.py; exit 1 ;;
  watch) exec python -u continuous760.py --watch ;;
  live) exec python -u continuous760.py --watch --submit-testnet-760 ;;
  *) echo "Use preview, watch or live"; exit 2 ;;
esac
