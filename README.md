# AXIOM · Engineering model verification

**2026 Bittensor Global Hackathon · Build a Subnet · Working prototype v0.5**

Can a formula still predict concentrate flow when an evaporator's feed changes? Three local solvers compete to infer equations from four examples. The validator checks units and tests each equation on 32 new inputs per problem.

[Watch the 48-second captioned demo](https://raw.githubusercontent.com/jj199-lab/axiom/main/AXIOM-Demo.mp4) · [Checkpoint summary](checkpoint.md) · [Recorded round](evidence.json)

## Reproduce the checkpoint

Using Python 3.12 on Linux or WSL, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python verify_round.py evidence.json
python replay.py evidence.json
python demo.py
```

Open http://localhost:8769 and select a result to inspect the expression and hidden cases.

| Local solver | Credits in recorded round |
| --- | ---: |
| Formula search | 256/256 |
| Basic search | 160/256 |
| Constant answer | 0/256 |

The demo uses the saved v0.4 round at testnet height 8,718,199 displayed in the v0.5 dashboard. These results cover one synthetic round. New rounds can differ. The fixed candidate library includes task-specific formulas. Live subnet deployment and on-chain weights are pending.

## How verification works

Optional testnet sampling uses bittensor==11.3.15. The read happens after replies. No transactions are sent.

Three loopback miners generate fresh Ed25519 keys at startup. The validator receives each public key via its subprocess pipe and checks a fresh challenge, public tasks and answers before awarding credit. These local keys have no Bittensor registration. History follows policy names across restarts. The optional bash start.sh adds an unsigned guest for local experiments. All weights are simulated.

Run python replay.py example.json to compare deterministic scores and tasks for the three built-in miners. Replay ignores timing and receipts. For independent receipt checks use python verify_round.py example.json. An embedded key alone cannot establish who ran a miner or attest to scoring or timestamps.

Run python verify_round.py evidence.json and python replay.py evidence.json to reproduce the v0.4 checkpoint checks. Run python status.py or use Check registration window for a manual testnet snapshot. The estimate uses the newest visible subnet registration plus NetworkRateLimit and one block. A subsequent registration can move the estimate. No wallet access, signing or automatic registration occurs.
