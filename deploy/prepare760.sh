#!/usr/bin/env bash
# Run only on a fresh Ubuntu 24.04 amd64 VM. Never copies keys or starts signing.
set -euo pipefail
base=/opt/axiom760
home=/var/lib/axiom760
rev=f2a486576d40fa8b2623003a217c250594dad555
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 && "$(uname -m)" == x86_64 && "$EUID" == 0 ]]
[[ ! -e "$base" && ! -e "$home" && ! -e /etc/axiom760 ]]
if id axiom760 >/dev/null 2>&1; then echo 'Use a fresh host'; exit 1; fi
unit="$(dirname "$(realpath "$0")")/axiom760.service"
test -f "$unit"
apt-get update
apt-get install -y git python3-venv ca-certificates
useradd --system --user-group --home-dir "$home" --shell /usr/sbin/nologin axiom760
install -d -m 755 "$base" /etc/axiom760
install -d -m 700 -o axiom760 -g axiom760 "$home" "$home/.bittensor" "$home/.local/state/axiom760"
git clone --no-checkout https://github.com/jj199-lab/axiom.git "$base/app"
cd "$base/app"
git checkout --detach "$rev"
test "$(git rev-parse HEAD)" = "$rev"
install -d -m 700 -o axiom760 -g axiom760 "$base/app/cycles" "$base/venv"
as_worker() {
  runuser -u axiom760 -- env HOME="$home" PATH="$base/venv/bin:/usr/bin:/bin" PYTHONDONTWRITEBYTECODE=1 "$@"
}
as_worker /usr/bin/python3 -m venv "$base/venv"
as_worker python -m pip install --only-binary=:all: -r requirements.txt
chown -R root:root "$base/venv"
chmod 755 "$base/venv"
test -x "$base/venv/bin/python"
as_worker python -m unittest -v test_continuous760
as_worker btcli tx set-weights --help | grep -F -- '--yes'
as_worker python ready760.py
as_worker python monitor760.py
install -m 644 "$unit" /etc/systemd/system/axiom760.service
systemd-analyze verify /etc/systemd/system/axiom760.service
systemctl daemon-reload
echo 'Read-only preflight complete. Service disabled. No keys installed.'
