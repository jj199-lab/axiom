# AXIOM 0.7 · Can a formula predict the next case?

Bittensor testnet · NetUID 760 · Build a Subnet

Three local solvers receive four examples per challenge. The validator tests their equations on hidden inputs, including values beyond the examples. Inspect the competing expressions, download the signed responses and check every score offline.

## Start from a clean checkout

No previous AXIOM release is required. In Linux or WSL with Python 3.12 run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python verify_round.py example.json
python replay.py example.json
python demo.py
```

Open http://127.0.0.1:8771 and select a result. The first four rows are named engineering tasks sampled from eleven families. The other four use generated expressions. The inspector shows postfix notation. For example, `a b * c /` means (a × b) / c. The browser displays rounded estimates. Python scores exact fractions.

## Try to break a round

Export a complete three-miner round. Run `python verify_round.py FILE` and `python replay.py FILE`. Try changing a hidden answer, weight or receipt in a copy. Verification must exit nonzero. The automated mutation suite runs with `python -m unittest -v test_v7`. The optional unsigned guest in bash start.sh is for exploration only. Its four-solver rounds cannot be exported as verified reports.

Before asking miners, the validator commits to the mode, seed, nonce, session keys and public tasks. Each signed challenge includes that commitment and the solver role. In testnet sampling mode a finalized block height is read after replies. The verifier regenerates all eight challenges and 256 test cases, checks the receipts and independently tallies the expressions. Replay additionally reruns the reference miners. The dashboard keeps history for display only. Latency is informational and unauthenticated in local mode.

Each challenge earns zero credit unless dimensions and all four public answers pass. The score is credited hits divided by 256. Weights are normalized squared scores, or all zero if nobody scores. Each task has 24 standard checks and eight extrapolation checks. Engineering cases include a boundary and extrapolate the first input. Generated cases extrapolate all three inputs. Four exact probe evaluations filter out duplicate functions within a round. This is a heuristic, not symbolic proof.

## Benchmark and limits

Running python study.py on seeds 0 through 29 with nonce 100 + seed gave the following synthetic results.

| Solver | Credits | Accuracy |
| --- | ---: | ---: |
| Formula search | 7680/7680 | 100% |
| Basic search | 2592/7680 | 33.75% |
| Constant | 0/7680 | 0% |

The public generator enumerates 1,344 templates before dimension filtering. The strongest solver searches this space and includes engineering-specific candidates. Exhaustive search succeeds. Repeats across rounds are possible. These are synthetic exercises with no measured experimental data. A validator can still discard rounds or choose the sampling height. Local signatures establish consistency with embedded keys only. They cannot establish independent ownership, timing or an unbiased task draw.

## Optional registered-hotkey trial

Use only the existing axiom testnet wallet with standard sr25519 hotkeys validator, formula, basic and constant. Run from the activated environment with btcli on PATH.

* python subnet760.py --check reads local hotkeys and checks ownership, activity and the validator permit against a fresh testnet metagraph.
* python subnet760.py --preview launches three loopback workers. Each hotkey signs a session binding. The validator signs the completed report. The CLI rechecks the roster before running btcli tx set-weights with --dry-run. Preview stops if more participants joined, commit-reveal is disabled, or the registered UIDs changed.
* Choose View latest signed trial in the dashboard. Verify the file with python verify_round.py FILE and compare embedded addresses with a fresh metagraph separately.

No weight transaction is sent. No endpoint is advertised. These processes run on one machine. The registered workflow has been tested with temporary keys and a simulated metagraph. Live wallet confirmation is pending. Never commit wallet files.

## Original checkpoint

[Checkpoint summary](checkpoint.md) · [48-second demo](AXIOM-Demo.mp4) · [Archived evidence](evidence.json)

The original testnet-sampled round and video predate v0.7. Run python replay.py evidence.json to check the archived digest, signatures and deterministic scores using the legacy solver. Arbitrary older exports are unsupported.
