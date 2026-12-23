# AXIOM 1.0 · Can a formula predict the next case?

Bittensor testnet · Subnet 760 · Build a Subnet

AXIOM compares reusable equations on hidden inputs. A chemical engineering instructor can inspect the proposed model, see how it behaves outside the training range and independently reproduce its score.
## Experimental benchmark · Total pipeline loss

Open **Experimental benchmark** in the dashboard or use the CLI. This standalone pilot leaves the synthetic tasks, search grammar, v9 signed report format and testnet weights unchanged.

**Public data is not hidden from miners.** This tests the evaluation pipeline and does not prove discovery. Only two points are held out. Feature choice, repeated attempts and prior access to the public table can bias results. The reference candidate is a local fit. The report contains no proof of independent participation or when a model was selected.

### Attribution and transformations

[Table 1, I. Santos-Ruiz, F.-R. López-Estrada, V. Puig and G. Valencia-Palomo (2020), *Simultaneous Optimal Estimation of Roughness and Minor Loss Coefficients in a Pipeline*](https://doi.org/10.3390/mca25030056), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). All six operating points were transcribed to [pipeline.csv](pipeline.csv) with SI column names and scientific notation. No imputation or interpolation. The source reports averaged head and flow readings and temperature-derived viscosity. The loader checks the exact CSV digest before calculating any values.

Use the paper's D = 0.0486 m and g = 9.79 m/s². Derive V = 4Q/(πD²), Re = VD/ν and K = 2g(Hin − Hout)/V². Both Re and K are dimensionless. K includes bends and fittings, so the target is total resistance for this apparatus. K values are derived from the published data.

Sort by Re. Fit on rows 1–4 (approximately 52,645–82,981) and reserve both highest flows (92,881 and 102,704). Linear regression minimizes squared K residuals. The power law uses least squares on log K versus log Re with no bias correction. For the candidate we manually chose 100,000/Re because the existing single-feature fitter accepts positive slopes. This choice is part of the experiment. The existing fitter estimates a slope and intercept on the four training points and rounds coefficients to four decimal places. No formula search was added.

| Model | Held-out mean absolute percentage error |
| --- | ---: |
| Linear | 2.253% |
| Power law | 0.746% |
| Existing basic fit using reciprocal Re | 0.112% |

A candidate must predict finite positive K throughout, beat both held-out mean relative errors by more than 1e-12, and stay within 5% on each held-out point. The 5% setting is a benchmark choice, independent of instrument uncertainty. With E as a fraction, qualifying credit = 100 × (1 − E) × (1 − 0.005 × max(0, tokens − 10)). Invalid or failing expressions receive zero. Only dimensionless Re, unsigned integer literals and arithmetic operators are accepted, up to 25 postfix tokens.

```bash
python experiment.py > my-report.json
python experiment.py --verify my-report.json
python experiment.py Re 1000 / > candidate.json
python experiment.py --verify candidate.json
```

The third command illustrates submitting a different expression. Quote '*' in shell input. Verification recomputes both fits, predictions and scores from the pinned data. Keep the [reference report](pipeline-report.json) for comparison. Reports are unsigned and verification checks numerical consistency only.


## Run the lab

A clean checkout and Python 3.12 are sufficient. Earlier versions require no migration.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python demo.py
```

Open http://127.0.0.1:8772 and select a cell. Export JSON preserves the original nonce. The Testnet round button samples a finalized height for local scoring. Use the CLI below for registered identities. The dashboard never submits weights. Run ./start.sh instead for a fourth local miner that repeats the basic strategy to demonstrate shared credit.

## Verify a round

```bash
python replay.py example.json
python replay.py evidence.json
python study.py > results.csv
```

Use python verify_round.py FILE for a downloaded report. The verifier reconstructs the tasks and independently tallies signed answers using the shared generator and math primitives. Local signatures only identify session keys. The original checkpoint, video and evidence.json document an earlier prototype. For v0.7 reports use commit ba90b98, and for v0.8 reports use 54f7d88.

## What earns credit

Each solver receives 12 examples, dimensions and a tolerance for each of eight shuffled tasks. The validator withholds titles, formulas and hidden cases. Input names are permuted. Miners sign a salted commitment to their eight answers before the validator asks anyone to reveal. Each exchange has a three-second deadline. A silent or invalid miner is recorded as unavailable and scores zero; the round still verifies. The validator alone observes this, so the report cannot prove a miner was not censored.

* Two engineering exercises demonstrate unit checks and earn zero.
* Three generated equations require correct dimensions and all 12 public answers before counting exact hidden hits.
* Three normalized regression tasks use unknown slopes and offsets with synthetic multiplicative noise up to ±0.5%. A hit allows 2% error. Credit requires varying predictions and lower error than the public mean predictor. Mean error E averages absolute residuals divided by max(1, absolute target), capped at one per case. Credit is 32 × max(0, 1 − 10E), discounted by 0.5% per token beyond 15. Expressions have at most 25 tokens.

Each task has 24 regular and eight extrapolation checks. Maximum credit is 192. Squared fractional credit sets merit. Miners with identical predictions on credited tasks share the group's maximum merit in proportion to their merits. This caps exact duplicates. Near-duplicates and dilution within a group remain possible.

## Reproducible benchmark

[30 local rounds](benchmark.csv), seeds 0–29, nonce 100 + seed. All 90 replies arrived. Mean credits out of 192 were 188.45 for formula search, 6.40 for basic search and 0 for constant answers. Timings include the response barrier and vary by machine.

The strongest solver shares the generator's candidate families and fits coefficients by least squares. Basic search omits scaling constants and fits individual variables. This measures recovery within a known synthetic family. This synthetic study does not evaluate independent operators or unfamiliar laws.

## Testnet trial

Owner records show registration at block 8718812, activation at 8718836 and identity at 8719339. The reference hotkeys validator, formula, basic and constant share the axiom wallet. Run on the owner's machine with existing testnet keys.

```bash
python subnet760.py --check
python subnet760.py --preview
```

The preview signs a local report with hotkeys, verifies it against historical testnet data and invokes btcli set-weights with --dry-run only. All active reference keys, the validator permit and a complete roster are required for preview. No endpoint is advertised. Without --preview the trial stops after saving the report.

For independent verification replace FILE with the saved trial filename.

```bash
python subnet760.py --verify FILE
python subnet760.py --verify-chain FILE
```

Offline verification checks internal consistency against embedded keys. Chain verification additionally requires a testnet node serving both finalized blocks. It checks the original subnet registration, owner, UIDs, activity, permit and block hashes. The anchor hash plus a validator secret determines task generation and nonce. The secret hash is bound into the round commitment and the secret is revealed in the report. Publish the printed hash before miners reply; the code does not do this for you. A validator can still share the secret with a miner. A block two heights later determines hidden cases. The live runner aborts if that target has already finalized before it checks replies. A recording alone cannot prove response timing or rule out a validator choosing a favorable start or discarding runs.

### Optional registered peer

An independently registered operator can run a loopback worker with their own wallet and hotkey.

```bash
python subnet760.py --serve-role formula --wallet mywallet --hotkey myminer --port 8872
```

Use a trusted private tunnel to forward that port to the validator's localhost. Add --peer-port 8872 to the preview, repeating for up to nine peers. No key files need to move. The hotkey signs an ephemeral session binding. The validator checks it against the roster. The transport is a private HTTP prototype with no automatic peer discovery. Keep it off the public internet.

Automated tests use temporary keys and mocked chain snapshots. The separate [finalized testnet observation](subnet760-snapshot.json) at block 8723760 records UID 0 assigning weight 1.0 to UID 1 with no pending commits. The earlier v0.9 trial used synthetic scores. This observation does not establish how those scores were produced or imply any payout. To dry-run a saved signed v0.9 report with the corrected CLI list format use `python subnet760.py --preview-file FILE`.
