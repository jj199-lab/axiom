# AXIOM 3.1 · testnet 760 operator

The worker signs only fresh testnet weight plans. It is optional. The existing scheduler remains preview-only. Never run both workers together. The 3.0 demo and archived competition are unchanged.

## First run on the existing WSL machine

Use an account with the existing testnet-only axiom hotkeys validator, formula, basic and constant. Keep the coldkey and recovery phrases out of deployments. Do not upload the wallet folder. Stop older watchers with Ctrl+C before starting. Review the checkout before running it with signing access.

```bash
cd ~/AXIOM-latest
git pull --ff-only
source ~/AXIOM/.venv312/bin/activate
python ready760.py
bash run760.sh preview
```

Preview runs the nine offline tests and one signed dry run. It can take several minutes. It sends no weight transaction. If the chain has a pending commitment or rate limit, wait for it to clear. Confirm the expected owner, active permit, network, report and zero estimated fee. If any hotkey requires interactive unlock, stop here. Never put a password in the launcher.

## Modes

- Run `bash run760.sh watch` to monitor and preview without sending.
- Run `bash run760.sh live` only if you intend ongoing unattended testnet signing. This uses btcli --yes. Estimated zero fees are checked before signing. Actual fees can differ.
- The default run scores the three owner-operated reference miners. It does not discover or contact the previous guest. To require a separately coordinated guest, run `python continuous760.py --watch --submit-testnet-760 --peer-port 8872` with the agreed local forward. If that peer disappears, this mode blocks. Do not use the default startup shortcut for a guest-required session.
- Stop with Ctrl+C. Keep Windows awake, online, signed in and the WSL window running. Display sleep is fine. To repeat at Windows user login, after verifying the worker, run `bash startup760.sh live` or `bash startup760.sh watch`. Remove with `bash startup760.sh remove`. This creates a visible Startup shortcut for this checkout. It does not run before login or recover a closed terminal. Only update the checkout while stopped.

The normal trigger is 1,800 finalized blocks (roughly six hours), half the cutoff if earlier, or six hours after a recorded send. Checks run every minute. Network errors back off to ten minutes. Windows alerts via msg.exe are best effort. A sleeping or powered-off machine cannot send alerts. Do not run an additional signer on another machine.

## Verification and recovery

Read `cat ~/.local/state/axiom760/status.json`. Each successful verification produces a separate BLOCK-INDEX.json there. Keep two consecutive receipts before claiming two real cycles. Round files remain under cycles/. The service checks finalized success, signer, last update, cleared pending queue and matching relative weights. Matching state cannot prove causality when successive rounds yield identical weights.

```bash
python ready760.py
python monitor760.py
# For a specific receipt replace BLOCK-INDEX with the transaction ID
python monitor760.py --tx BLOCK-INDEX
```

An interrupted send leaves pending.json. Stop the worker and inspect the saved receipt and chain before changing anything. If the transaction ID is known, reconcile it using monitor760.py and record the verified ID as tx in pending.json to resume monitoring. If no submission occurred, archive the marker only after independently confirming no pending or included transaction. Never blindly clear a marker. A mismatched reveal, nonzero fee estimate, incomplete replies or a flagged allocation needs review.

## Optional public reporting

[Scheduled observations](https://github.com/jj199-lab/axiom/actions/workflows/observe760.yml) run at minutes 07, 22, 37 and 52 UTC. To retry, use Run workflow on main. The read-only job queries the metagraph and pending commitments at one finalized block, checks the original registration and owner, and passes a public summary to a separate publishing job. Only that job receives repository write access through the temporary Actions token. No Azure login, wallet or laptop is required.

If a check fails or the block fails to advance, the previous observation stays in place. Inspect the Actions logs before restarting the validator. For local worker information use `python statusfeed760.py` on the operator host. Leave the legacy `--publish` loop off to avoid competing writers.

[Status page](https://axiom-760.vercel.app/status.html) shows public testnet observations. After 30 minutes a reading is stale. Missing observations never count as uptime. Chain activity differs from service reachability. Public reporting does not publish full round evidence or private network details.
