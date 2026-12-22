#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python3 guest.py &
guest=$!
trap 'kill "$guest" 2>/dev/null || true' EXIT
sleep 0.5
kill -0 "$guest" 2>/dev/null || { echo "Guest unavailable. Run python3 demo.py for three miners."; exit 1; }
python3 demo.py --guest-port 8871
