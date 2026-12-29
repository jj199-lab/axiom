# AXIOM cloud staging

Dedicated fresh Ubuntu 24.04 x86-64 VM with systemd and outbound HTTPS/WebSocket access only. Check free allocation, storage, egress and IP costs before provisioning. No inbound miner ports are needed for the reference-only worker. Verify the server SSH fingerprint independently. Keep WSL running during read-only staging.

From a trusted checkout, review both files and run on the VM:

```bash
sudo bash deploy/prepare760.sh
```

This creates a dedicated account, installs dependencies and checks testnet access at a pinned release. A successful run leaves the service disabled. It does not provision a VM, copy any wallet, enable signing or publish status.

## Cutover checklist

1. Confirm testnet 760, owner, permit and advancing finalized blocks on the destination. Ensure time synchronization works. Verify that the four hotkeys are disposable testnet-only keys, never used for mainnet. If uncertain, stop. A test network flag cannot prevent a copied key from being used elsewhere.
2. Wait for the old worker's last receipt and no pending transaction. Remove Windows autostart with `bash startup760.sh remove`, stop the old worker and reporter with Ctrl+C, and verify no worker remains. Never start another signer with an unresolved pending.json.
3. Only after separate approval, provision the four hotkeys validator, formula, basic and constant directly over verified SSH into /var/lib/axiom760/.bittensor/wallets/axiom/hotkeys with restrictive permissions (directories 0700, files 0600, owner axiom760). Keep the coldkey, mnemonic, passwords, SSH private keys and GitHub credentials off the VM. Never paste secrets into chat. If the CLI requires a public coldkey address file, only the public coldkeypub.txt is eligible.
4. From /opt/axiom760/app run a full preview under the service account before enabling anything.

```bash
sudo -u axiom760 -H env PATH=/opt/axiom760/venv/bin:/usr/bin:/bin NO_COLOR=1 python continuous760.py
```

5. After confirming the dry run and exclusive signer, an operator can enable recurring testnet writes with `sudo touch /etc/axiom760/enable-testnet-signing` and `sudo systemctl enable --now axiom760`. Inspect `sudo journalctl -u axiom760 -f`. Check two distinct verified receipts under /var/lib/axiom760/.local/state/axiom760. Monitor disk and status separately. This unit does not publish GitHub telemetry. Without a separate publisher the website goes stale.
6. Rollback requires stopping and disabling the VM service, removing its enable marker and confirming no pending or uncertain send before resuming WSL. If the host cannot be reached, confirm shutdown from the provider before any local restart.
