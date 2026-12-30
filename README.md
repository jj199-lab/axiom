<img src="assets/axiom.svg" alt="AXIOM" width="78">

# AXIOM 3.0 · Engineering equation verification

**Build a Subnet · Bittensor testnet 760**  
[Guided demo](https://axiom-760.vercel.app/?tour=1) · [72-second captioned video](AXIOM-v3-demo.mp4) · [Pitch and pilot plan](PITCH.md)

Can an equation fitted at low flow predict high-flow losses? AXIOM compares competing equations on withheld inputs. The independent pressure round used simulated data and previewed weights. Public experimental studies are separate, offline and visible to miners.

[Validator 3.1 setup](CONTINUITY.md) · [Testnet status](https://axiom-760.vercel.app/status.html)

## Review a pump curve in two minutes

[Open Pump review](https://axiom-760.vercel.app/pump.html) and save the audit JSON. Recalculate it independently with Python 3.10+ using `python verify_pump.py pump-example.json`. The checked-in example uses the [nine published pump readings](BENCHMARKS.md). On the three highest flows, the fixed squared-flow fit averaged 0.364% absolute error, linear 0.461% and power 1.394%. This retrospective example was selected after seeing the data. It is separate from the registered competition and the original 17-series study.

For a private review use **Use my readings**, enter lower flows and reserve the highest third of flow levels. Include your current model’s predictions on every higher flow if available. Record the displayed digest with an independent custodian before obtaining high-flow measurements. Run `python verify_pump.py axiom-pump.json RECORDED_DIGEST`. The digest checks consistency. Independent custody establishes timing and data provenance. Never post confidential reports. For offline use serve the website directory on localhost with `python -m http.server 8845 --bind 127.0.0.1 --directory website` and open /pump.html.

Run `python integrity_study.py` to reproduce the [80-scenario incentive check and commercial assumptions](PITCH.md#decision-evidence).

## Replay

From the repository root on Linux or WSL with Python 3.12 installed, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python replay760.py
```

No wallet required. Add `--chain` for the historical testnet checks. Run `python ready760.py` separately for current network status. [See the signed trial](#reproduce-the-independent-trial).

## Acknowledgements

Thank you to [@KOL2016](https://github.com/KOL2016), creator of [Subnet Red Team Kit](https://github.com/KOL2016/subnet-red-team-kit), for testing our setup instructions and running Relative in [AXIOM’s first independent testnet trial](#reproduce-the-independent-trial). Their clock diagnostics helped us investigate a signed-request failure. They also helped refine the duplicate-submission test and added a cross-coldkey regression scenario to [SRTK v0.5.0](https://github.com/KOL2016/subnet-red-team-kit/releases/tag/v0.5.0).

## Release history

**v2.9 [Subnet economics](https://axiom-760.vercel.app/economics.html)** compares a dated burn report with approximate issuance. Explore a configurable proportional reserve reduction in a simplified fee-free constant-product pool. The example does not use live reserves or provide trade quotes. Run `node test_economics29.cjs` from the repository root to verify the calculator. No validator or wallet changes.

**v2.8 [Subnet Atlas](https://axiom-760.vercel.app/atlas.html)** lets you search and compare 145 mainnet entries. [Snapshot](website/atlas.json) transcribed from Chain Ink (@0xchainink), 29 December 2026, citing TaoStats. USD figures are rounded historical estimates. Categories and summaries are editorial. IDs may be reassigned. AXIOM is shown separately on testnet. Run `python -m unittest test_atlas28` to check rank order, IDs and concentration.

**v2.7 [Adaptive miner](https://axiom-760.vercel.app/adaptive.html)** qualified on 2 of 17 public series, including a numerical near-tie on pump head. It lowered error on 6 of 15 comparable series. Search remains the default. [Offline replay and limitations](ADAPTIVE.md).

**v2.6 [Research lab](https://axiom-760.vercel.app/research.html)** compares four methods at three training sizes. Five of 15 comparable series changed leaders. Two had no valid final fit. [Method and replay](RESEARCH.md). Timing is descriptive only.

[Explore experimental data](https://axiom-760.vercel.app/benchmarks.html) · [Reproduce the benchmark and review licenses](BENCHMARKS.md)

**v2.5** adds 170 published response pairs across 17 series. Search qualified on 0 of 17 against both baselines and the physical and error checks. Public data is visible to miners, so this tests the pipeline and cannot prove discovery. Run `python benchmark25.py` after setup. The operator and subnet scoring are unchanged.

AXIOM is a Bittensor testnet subnet where miners compete to build engineering models that generalize to unseen operating conditions. Validators score their predictions and propose weights based on performance.

The hosted site runs simulations in the browser and displays archived evidence. Only the local operator can query the current testnet roster.

[Validation and measured costs](VALIDATION.md) · [Private lab pilot](LAB-PILOT.md) · [Documentation](https://axiom-760.vercel.app/docs/)

## Supervised validator · v2.4

From a Linux or WSL checkout with the existing AXIOM environment activated, run these separately.

- `python schedule760.py` checks the current finalized state once without opening a wallet.
- `python schedule760.py --watch` monitors only.
- `python schedule760.py --watch --preview` runs fresh signed reference competitions and calls btcli with --dry-run when due. This requires the operator’s testnet keys and btcli. No remote miner is contacted. Absent UIDs receive zero in the preview. For a coordinated guest session stop this process first and use the peer instructions in MINER.md.

Keep the terminal and machine awake. Ctrl+C stops the loop. It polls every minute when healthy. The trigger is the larger of 30% of the cutoff or two tempos remaining, or inactivity with a permit. It waits through pending commits, rate limits, unavailable permits, stale reads and disabled commit-reveal. After success, previews pause for one tempo even after restart in this checkout. Failed attempts retry after five minutes. A checkout lock prevents concurrent schedulers here. Other machines and manual operators are outside that lock.

**Human approval remains necessary.** Review cycle.json and rerun a fresh preview if the round is older than one tempo. The scheduler signs trial records only. It never signs or submits a weight transaction, never publishes and cannot keep the validator active by itself.

### Who contributed the same predictions?

New registered reports bind a per-round attribution summary into the validator signature. The verifier reconstructs each complete ordered vector of held-out float predictions and groups identical vectors without salts, UIDs or metadata. A positive-share match across owners stops the operator plan for review. It does not erase the proposed scores. Single-owner duplication remains subject to the existing owner cap. Approximate similarity still follows v2.3 scoring.

Run `python attribution24.py` for an offline view of the verified historical report. The resulting summary is derived locally. It was not part of the original signature. Exact agreement over finite cases cannot prove copying, creation time or authorship. Incomplete vectors are excluded. No automatic reassignment or first-author bonus is applied. Run `python -m unittest -v test_v24 test_handoff test_operator` to reproduce the checks.

## Reproduce the independent trial

On 27 December 2026 one external operator ran Relative alongside three owner-operated references on Bittensor testnet 760. Search and Relative qualified on 8/8 simulated pressure tasks each. Their proposed weights were 50.0004% and 49.9996%. Basic and Constant received zero. The validator previewed this round without submitting weights.

[Signed v2.1 report](evidence/independent/a10751fd36e8c6d2.report.json) · [Manifest](https://github.com/jj199-lab/axiom/commit/3f541293680a48bd7f4a551c41f5ee54aaa80d45) · [Sealed commitments](https://github.com/jj199-lab/axiom/commit/688798d857193fc78f5201a6723b386a3ca1d796) · [Release notes](RELEASE-v2.3.md)

From the repository root in a Python 3.12 virtual environment, run

```bash
python -m pip install -r requirements.txt
sha256sum -c evidence/SHA256SUMS
python compare_trial23.py evidence/independent/a10751fd36e8c6d2.report.json
```

The offline command verifies the pinned original signatures and scores before comparing hypothetical duplicate entries. It does not query historical chain state. Only the original round was signed. The participant consented to publishing this complete report. Future reports remain local by default.

## Ecosystem contributions

AXIOM’s independent trial prompted a question. If eight more wallets submit the same equation, should that equation earn more? Our offline replay showed the original and eight copies taking 90% together under v2.1. Under v2.3 the whole group retained its single-entry share of about 50%. The eight copies were simulated.

Subnet Red Team Kit v0.5.0 added this cross-coldkey scenario and credited DREAM / AXIOM in its [changelog](https://github.com/KOL2016/subnet-red-team-kit/blob/v0.5.0/CHANGELOG.md) and [scenario documentation](https://github.com/KOL2016/subnet-red-team-kit/blob/v0.5.0/docs/cross-coldkey.md). We reproduced its seed-42 example with 200 rounds and eight copies. The copies earned 6.30% without its cap and 0% with it in that configuration. SRTK assigns the class budget to the lowest UID. AXIOM divides it by squared credit. Neither rule proves who created a submission.

[Explore the comparison](https://axiom-760.vercel.app/#ecosystem)

## v2.3 evaluation

Run `python -m unittest discover -v`, then `python study23.py` to reproduce precision23.json. Run `python demo.py` and open http://127.0.0.1:8772/#precision to inspect the three synthetic sets. Run `python compare_trial23.py PATH_TO_REPORT` for the exact-copy comparison.

New registered rounds use round-v4. Older signatures and local simulations keep their own rules. Model fitting and qualification thresholds are unchanged. Across eight tasks, models within 20 parts per million at every test point share a budget. Rounded versions of finer coefficients matching across the entire round receive no separate allocation when outside that band unless the coarser fit improves case credit by more than 0.005. Exact polynomial coefficients with constant divisors are normalized. Other expressions use structural matching. For eligible entries the best per owner competes. A cluster's best entry competes under v2.2 grouping and its members divide the resulting budget by squared credit. A qualified answer may receive zero allocation.

The 20 ppm and 0.005 choices are experimental. They can group independent fits and favor greater precision. Missing cases, nonuniform changes, different functional forms and larger perturbations remain open. No proof of originality, general Sybil resistance or production readiness. One reserve case had no qualifiers. Such cases retain zero weight. Partial budgets block transaction preview. New preview checks reject wrong networks, repeated UIDs and invalid totals before invoking btcli.

The 150 seeded rounds each use eight cases. The original 50 reproduce the earlier test. The other 100 use separate seeds. All draw from one simulator. Each variant rounds Search coefficients to two, three, four or five decimals and is rescored as a separate synthetic owner. The independent guest did not participate in this simulation. Public engineering data is accessible to miners and tests the pipeline only.

## Historical v2.2 candidate · 27 December 2026

Run `python -m unittest discover -v` and `python demo.py` with the existing AXIOM environment. Visit http://127.0.0.1:8772. No wallet is needed for the offline suite.

New registered pressure manifests use prediction-families-v3. Historical manifests retain their scoring. After selecting one entry per owner within each case, the validator keeps the existing 0.5% group budget. Inside each group, predictions within one part per million of a representative on every held-out value share one budget based on the highest squared credit in that family. Members divide it in proportion to squared credit. This experimental threshold was chosen after observing the pilot. It has no independent calibration. Local simulations retain historical rules.

The 27 Dec v2.1 round used one guest and three references. Relative and Search each qualified on 8/8 simulated cases. No weights were sent. With eight hypothetical additional Search copies on separate coldkeys, Relative retained 49.9996% in the new offline replay versus about 10% before. Copies still took 44.44% combined from Search's budget. The rule cannot detect provenance, guarantee rewards to the first author or stop sufficiently different submissions. The boundary test demonstrates dilution at 1.1 ppm in a constructed example. No claim of general Sybil resistance.

The report is now public. Run `python compare_trial22.py PATH_TO_REPORT` to verify and compare. The public commitments alone cannot reproduce the full round. The GitHub fallback checks a public repository and exact contents but an authenticated read does not establish anonymous availability. Signed requests expire after 20 seconds. The receiver retains its 30-second upper bound and single-use check.

## Compare two miners · 2.1

Open **Compare** in the browser edition. The dashboard embeds [100 paired rounds](comparison.json). Select a column or use the slider to inspect a round. Export JSON for the complete set. Reproduce it with Python 3.12 using `python comparison.py`. Verify the comparison and both authenticated guest rehearsals with `python -m unittest -v test_comparison test_handoff`.

Both miners know the simulated pressure family y = ax + bx². Search fits y/x against x by ordinary least squares. Relative uses weights (x/y)² in that regression, minimizing squared relative residuals. It represents positive coefficients as bounded rational numbers. The official evaluator uses mean absolute percentage error, per-point tolerance, baseline comparisons and a complexity penalty. A lower training objective need not improve the test score.

For i from 0 to 99 the public inputs to pressure.generate are `comparison-{i}` and `holdout-{i}`. Each pair shares 8 beds, 12 training examples and 32 higher-flow checks per bed. A win means lower round mean absolute percentage error. Average shares assume two distinct simulated owners under the 2.0 rules. These are unsigned, reproducible simulations. They do not establish independent operation, testnet participation, discovery or general superiority.

| Method | Round wins | Qualified beds | Mean error | Simulated share |
|---|---:|---:|---:|---:|
| Search | 46 | 800/800 | 0.41794% | 49.99933% |
| Relative | 54 | 800/800 | 0.41661% | 50.00067% |

The difference is small. The guest option is opt-in and leaves the owner reference miner and validator scoring unchanged. See [guest instructions](MINER.md). The original Claude-labelled submission informed the method. Its source files and signed local report are excluded from public distribution.

## Pressure competition 2.0

Read the [audit response and remaining limits](REMEDIATION.md). Run the validator and all registered guests from the same 2.4 revision. Older reports retain their original scoring rules. The new protocol changes registered pressure rounds only. The local pressure lab also preserves allocation when a miner is silent.

Use `python -m unittest -v test_security_v2 test_handoff` for an offline rehearsal. The independent guest in this test uses temporary credentials and simulated registration. A failed or absent guest cannot satisfy `--min-independent 1`. Automatic weight submission remains disabled.

## Browser edition · v2.4

Open `index.html` directly or run `python demo.py` at http://127.0.0.1:8772. The full Python lab remains at /validator.html. The browser page embeds the public v1.8 pipeline report, policy results, cycle14 snapshot and evidence checksums. The public measurements are visible to miners. Holding out two high flows tests this pipeline and cannot establish scientific discovery. Head losses are illustrative estimates.

The browser competition runs a separate synthetic exercise. It does not change search, signed scoring or network weights. The network panel starts with the dated snapshot. On request the standalone page reads finalized chain height over WebSocket. The local server can additionally refresh the subnet roster through monitor760. A failed refresh leaves the previous reading labeled. File checks compare bytes locally and do not validate signatures.

Bittensor testnet · Subnet 760 · Build a Subnet

[Start the wallet-free miner rehearsal](MINER.md) · [Scientific and incentive review](REVIEW.md) · [Security reporting](SECURITY.md) · [MIT license for original code](LICENSE) · [Rights and attribution](NOTICE.md)

AXIOM evaluates pressure-drop equations for extrapolation to higher flows. This release runs bounded competitions, records costs, checks registered identities and converts scores to a proposed weight vector. Scheduled runs cannot sign a weight transaction. The original archived weight commitment predates the pressure trial.

## What changed in v1.8

- **Validator alerts.** Run `python watch760.py` once or `python watch760.py --watch` in a dedicated terminal. While running, it reads finalized state every minute and warns when the remaining margin reaches the larger of two tempos or 20% of the cutoff. Missing permits, inactivity and RPC errors are distinct conditions. Use `python watch760.py --watch --json` for timestamped JSON lines. After RPC errors the monitor backs off from 5 to 60 seconds. A regressing block is unknown, and 180 seconds without forward progress triggers a stale alert. Single checks exit 0 for healthy, 1 for an alert and 2 for unknown. A terminal bell depends on local settings. This cannot refresh weights, run while the laptop sleeps or predict exact epoch timing.
- **Guest onboarding.** After the wallet-free rehearsal and coordinated registration, the [guest launcher](MINER.md) checks the miner hotkey against subnet 760 before starting the reference service on loopback. Registered sessions now require the 2.0 protocol.
- **Allocation.** Historical v1.8 rounds commit to best-per-coldkey-v1 and a mapping of miner roles to the lowest miner UID under each coldkey. Chain verification reconstructs the mapping at the anchor block and previews check it again. Offline verification only authenticates the signed declaration. Legacy rounds and wallet-free local simulations retain their previous per-entry rule. No new on-chain allocation is claimed.

### Reproduce the comparison

Run `python policy_replay.py` or open the policy replay in `python demo.py`. Two signed archives provide 16 simulated pressure cases. Only the inputs and original answers come from those records. Guest entries and ownership assignments are hypothetical. The reference fitter is the only qualifying original entry in these cases.

| Matching guest entries | Previous combined share | New combined share |
|---|---:|---:|
| One guest coldkey, one hotkey | 50% | 50% |
| One guest coldkey, three hotkeys | 75% | 50% |
| Three guest coldkeys, one hotkey each | 75% | 75% |

This limits duplication within a single prediction group and coldkey. Independently operated miners can converge on the same equation. Several people can share one coldkey and one person can own several. The rule neither identifies copying nor guarantees resistance to multiple identities.

For optional integration, use a reviewed checkout of [SRTK v0.4.2](https://github.com/KOL2016/subnet-red-team-kit/tree/03bcbf9018d76288fcc93076d9ceb68aff2a5843) in an isolated environment. From the AXIOM root run

```bash
PYTHONPATH=/path/to/subnet-red-team-kit python policy_replay.py --srtk > replay.json
cmp replay.json policy-results.json
```

The adapter consumes per-hotkey simulated shares relative to Search. Its multiplier is a ratio, not the combined share. The checked-in results include the adapter output. This exercises Incentive CI conversion only. It is not a full SRTK gate run or evidence of a live attack.
## Chain activity and signed participation

Version 1.7.1 reports chain activity separately from registration. An inactive permitted validator may rehearse and preview. All registered UIDs must be accounted for, including inactive ones. Version 2.0 records absent UIDs and missing replies with zero share. The external_uids and external_coldkeys fields retain their active-only meanings. Use registered_external_uids and registered_external_coldkeys for onboarding. A preview cannot refresh on-chain activity or demonstrate acceptance of a future transaction.

## Next testnet trial

[Volunteer for the independent miner trial](https://github.com/jj199-lab/axiom/issues/1). Before publishing, run `python ready760.py --github` in the validator environment. The command reads the finalized roster, lists active external UIDs, counts distinct external coldkeys and checks GitHub push permission. Drop --github for a roster-only check. A distinct coldkey by itself cannot prove a separate operator.

When an external miner has agreed to public participation and the private tunnel is ready, check the forwarded port and require a different owner for the competition.

```bash
python peer760.py 8872
python operator760.py --registered --peer-port 8872 --min-independent 1 --publish-github jj199-lab/axiom --preview
```

The second command writes public commitments and only previews the weight transaction. Include a separate forwarded port for every additional registered miner. If no external miner is available, keep the archived replay clearly labeled as owner-operated.

## Review the December 23 registered round

After installing requirements in a Python 3.12 virtual environment, run these commands in the project directory.

```bash
sha256sum -c evidence/SHA256SUMS
python archive760.py
python demo.py
```

Open http://127.0.0.1:8772/validator.html and select **Replay signed round**. The [six archived records](evidence/cycle14) include the signed manifest, seals and report plus the operator log, snapshot and proposed allocation. The replay checks signatures, regenerates simulated cases, recomputes scores and compares the operator records. Those records are supporting data from the operator. For a separate historical check against a testnet node run

```bash
python operator760.py --verify-chain evidence/cycle14/f420b933d73efd33.report.json --expect f420b933d73efd33e3f884a8b096ddb96c2091db9f800d54ef8b4c6bc9cdefb8
```

Search qualified on 8/8 simulated beds at block 8724104. All four hotkeys shared one coldkey. The 100% UID 1 allocation was a dry run. Publication occurred after the round. This archive does not demonstrate independent participation or advance publication.

## Publish a new registered round (optional)

The validator needs a GitHub CLI login with write access to a public repository. Check access with `gh auth status --hostname github.com`. With participant consent, run

```bash
python operator760.py --registered --publish-github jj199-lab/axiom
```

This makes two public commits to the default branch under commitments/. The manifest includes public identities and session attestations. The second file adds sealed commitments. The operator fetches each file by commit SHA (anonymous first, authenticated gh on HTTP 403/429, marked authenticated_readback in the receipt) and compares its contents before dispatch and before requesting openings respectively. Keep both URLs in cycle.json. The report stays local. GitHub failures stop the round and prior commits remain visible. Slow publication can miss the training or holdout deadline. Restart a failed round with a fresh commitment. A repository controlled by the operator cannot independently certify timing.

For an external miner, first arrange the private tunnel described below. Run `python peer760.py 8872` to check the forwarded session attestation, registered testnet UID and different owner coldkey. This check alone cannot prove current key possession. Add `--peer-port 8872 --min-independent 1` to the registered command for the signed competition. No public commits occur by default.

## Replay a public commitment

Run `python witness.py` after setup to check all three signed files and recompute the scores offline. In a full Git clone of main, `python witness.py --history` also checks the pinned commits, their order and the staged file contents. A ZIP lacks Git history.

1. The [manifest](https://github.com/jj199-lab/axiom/commit/f0e9f561d43b4175768203ee602935d3d381f21f) was read back from GitHub before dispatch.
2. The [sealed replies](https://github.com/jj199-lab/axiom/commit/96da4b0919b304b651ca14556dcc40a888586eb1) were read back before the validator asked for openings.
3. The [report](evidence/public/5c2ccf736ca6608f.report.json) reveals the simulation seed. Search qualified on 8 of 8 simulated beds with 0.990511 credit. Basic and constant earned zero.

This demonstration used temporary local keys. The operator paused for each GitHub publication. Regular runs do not push to GitHub. Git history lets reviewers inspect the order of recorded snapshots. The publisher controls the repository, so history alone cannot establish wall-clock timing, rule out earlier private runs or prove independent operation. This run sent no weight transaction.

## Join an external trial

Use the [miner intake form](https://github.com/jj199-lab/axiom/issues/new?template=miner.md) to coordinate before registering. For an already registered testnet miner, run the service described below with your own wallet. After arranging a private tunnel, the validator can run

```bash
python operator760.py --registered --peer-port 8872 --min-independent 1
```

Repeat --peer-port for other registered peers. To audit the historical roster, use `python operator760.py --verify-chain FILE --min-independent 1` with the report path. This requires at least one distinct peer coldkey outside the subnet owner's wallet. Multiple UIDs under one coldkey count once. A separate wallet cannot establish a separate human operator. The archived registered round has zero external owners and should fail this threshold.

## Try the pipeline pilot

Run `python pilot.py` for the [public six-point example](https://doi.org/10.3390/mca25030056) or `python pilot.py private-pilot/run.csv` locally for one fixed pipeline. Supply a CSV with headers `Re,K` and at least six distinct positive Reynolds numbers with positive measured total loss coefficients. Both quantities are dimensionless. Keep private data outside the repository or in the ignored private-pilot directory.

The highest third of distinct Reynolds numbers, rounded up, stays together for evaluation. Repeat measurements share a split and each row contributes equally. The existing reciprocal fit must beat both linear and power-law mean absolute percentage errors and stay within 5% on every held-out row. Credit loses 0.5% per expression token beyond ten. Invalid predictions stop the comparison. No missing values are filled. Public data is available to miners, so this tests the pipeline and cannot prove discovery. This screening exercise has no weight effect. Engineering approval requires separate review.

**Pilot question.** Can a process engineer check a proposed correlation against two baselines in under 15 minutes? Ask three engineers to run the comparison privately, record time and compare with their current workflow. Seek two completed reviews and one request to repeat on another dataset before proposing a paid trial. These are targets. Customer demand remains unverified. [Share non-sensitive feedback](https://github.com/jj199-lab/axiom/issues/new?template=pilot.md).

## Verify a real registered round without a wallet

After the Python 3.12 setup below, use these commands from the repository root. The first three checks work offline. The last needs a Bittensor testnet node with historical state.

```bash
sha256sum -c evidence/SHA256SUMS
python operator760.py --verify evidence/registered/pressure-1ecb631f04eb7c4b.report.json
python evidence/check_pressure.py
python operator760.py --verify-chain evidence/registered/pressure-1ecb631f04eb7c4b.report.json --expect 1ecb631f04eb7c4b9d052ae3551a4bce63a24f7c035d910d3c0fc372f764d96c
```

[Manifest](evidence/registered/pressure-1ecb631f04eb7c4b.manifest.json) · [Sealed commitments](evidence/registered/pressure-1ecb631f04eb7c4b.sealed.json) · [Signed report](evidence/registered/pressure-1ecb631f04eb7c4b.report.json) · [Original v1.2 runner](https://github.com/jj199-lab/axiom/commit/fa8476600d791a68abbeadd0300c92a7a49f427d)

All three registered reference miners responded. The pressure fit qualified on 8/8 simulated beds and received 99.1648% mean credit. Basic and constant qualified on none. This corresponds to a simulated 100% share for UID 1. The registered roster and validator permit were checked at 8,723,995 and the holdout used the finalized hash at 8,723,998. All four hotkeys share an owner. The round demonstrates parameter recovery using a known equation family. Publishing these files after the round cannot prove advance publication. The Python cross-check independently recalculates 768 predictions, baselines and credits using the standard library. Use the main verifier for signatures and share calculations.

## Validator operations

```bash
python monitor760.py
python monitor760.py --tx 8722173-0006
python operator760.py --local --cycles 2 --interval 5
python operator760.py --registered --preview
```

The first two commands are public reads. The [recorded transaction observation](evidence/testnet-8722173-0006.json) confirms a successful testnet mechanism-0 commitment by the validator, its fee and a later weight row. The observation checks pending status by commit block and reveal round. The encrypted call and later row cannot identify which off-chain score report produced the transaction. No pressure round is attributed to that transaction.

The third command runs wallet-free local tests. The fourth requires configured hotkeys and performs one registered round with a btcli dry run. Omit --preview to log a proposal without invoking btcli. Set --cycles from 1 to 100 and --interval to the positive number of seconds to wait after each run. Defaults are one cycle and 120 seconds. Exceptions stop the loop. Each cycle starts new miner sessions. Keep the process running for scheduled tests.

Cycle folders under cycles/ include the three signed stages, a finalized observation for registered rounds, a proposal when eligible, and cycle.json with elapsed time and CPU seconds including terminated children. Costs exclude hosting, remote peers, electricity and idle capacity. No transaction fee is incurred by this runner. The dashboard reads the last ten cycle logs and can load saved registered reports. **Inspect block 8,723,995** opens the archived trial.

A preview requires all three stages to match, all replies, both historical hashes, a matching current registered roster, a permit, a complete allocation, a report no older than one tempo after the target block, no pending owner commitment, an elapsed rate limit and compatible chain weight constraints. It fails closed when positive shares would require clipping. The one-tempo window is a local freshness rule. Repeated dry runs have no effect on the chain.

### Optional public readback

If you already operate a static HTTPS directory, provide both --publish-dir and --public-url pointing at the same directory. Only the signed manifest and sealed commitment record are copied there. These expose public addresses, session keys and signatures. Each file must be retrievable unchanged via HTTPS before the next stage. Files are created exclusively and a failed readback stops the round. Ensure the directory serves new files promptly. The three-block deadline still applies. Publication is disabled by default. Readback demonstrates availability to the validator only. For independent timing evidence have an outside observer retain the records as they appear.

### Independent operator onboarding

The monitor lists registered on-chain hotkeys, shared ownership, permits and whether an endpoint is advertised. No automatic outbound connection is made. An independently registered miner can run the following under its own wallet and provide an authenticated private tunnel to the validator.

```bash
python join760.py --wallet mywallet --hotkey myminer --port 8872
```

On the validator, forward the miner service to localhost port 8872 and add --peer-port 8872 to the registered operator command. Repeat with a distinct port for each peer. A peer must be registered and sign its own session binding. Up to nine additional peers are supported. Never send key files or passwords. Absent peers receive zero share.

AXIOM screens equations for process engineers who want to know how a model behaves beyond its calibration range. The pressure competition uses fresh **simulated** data. The historical experimental benchmark uses public measurements. Neither mode pays rewards.

## Run a fresh pressure competition

Use Linux or WSL with Python 3.12. No earlier release or wallet is needed for local runs.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -q
python contest.py --verify evidence/pressure-local.json
python contest.py
python demo.py
```

Open http://127.0.0.1:8772/validator.html. Select a bed and compare errors and model groups. **Run fresh round** regenerates both calibration observations and held-out cases. **Export signed JSON** preserves the original report. The dashboard signs local rounds in memory. Use the CLI to retain pre-reveal files.

For a registered trial only, use the machine with the axiom hotkeys. No transactions are submitted.

```bash
python contest.py --registered
python contest.py --verify-chain FILE --expect DIGEST
```

Replace FILE with the printed .report.json filename and DIGEST with the full manifest digest retained before answers were collected. The validator uses registered loopback workers. Add --peer-port PORT for each additional operator through a private tunnel as described below. At most nine additional peers may connect. A registered trial requires the owner, permit, three reference workers and live RPC. Absent peers and missing responses earn zero. Select **Load registered round** to inspect a saved pressure report. The dashboard verifies embedded signatures only.

## What the simulation tests

Eight dimensionless packed-bed pressure curves follow y = αx + βx². Here x is normalized flow velocity and y is normalized pressure drop. The coefficients summarize viscous and inertial losses. Both vary from 0.2 to 2.4 in steps of 0.001. Each bed has 12 stratified training points at x = 0.260–0.499 and 32 higher-flow tests at x = 0.550–1.189. Observations have uniform multiplicative noise of up to ±0.5%. This is an illustrative simulator with no claim of experimental calibration.

Miners receive noisy input and output pairs with no parameter values. The pressure reference knows the equation family and regresses y/x against x. Basic uses a straight line and Constant uses the training mean. The expression language remains fixed at 25 postfix tokens with a as the single input. This checks coefficient recovery under a known law. No new formula search was added.

## Commitments and verification

1. A registered validator commits to a fresh secret digest, rules, sessions and future training block. The finalized hash five blocks after the anchor and the committed secret determine training samples. Local rounds bind a digest of the generated tasks. The CLI writes a .manifest.json file.
2. Each miner signs a salted answer commitment bound to its assigned name, key and round. The validator collects commitments or timeouts from all slots and signs a .sealed.json record before requesting answers.
3. A registered run waits for the finalized hash ten blocks beyond the anchor. It stops if that block was already finalized at the post-response check. Local runs use a secret-derived seed. The signed final report reveals the secret, commitments and replies.
4. The verifier regenerates every input and score. The chain check additionally compares the historical registered roster, validator permit and all scheduled hashes. The optional --expect check pins the manifest to a previously retained digest.

The files alone do not prove when anything was published. There is no external timestamp service. A validator can share information, discard rounds or withhold a reply to influence allocation. Reference keys share one operator. Historical v1.1 evidence below does not demonstrate a live v1.2 run.

## Scoring and copy controls

Models must be positive and finite throughout. Every test error must stay within 5%, and mean absolute percentage error E as a fraction must beat the training-only linear and log-log power fits by more than 1e-12. Credit is (1 − E) × (1 − 0.005 × max(0, tokens − 10)). Failed cases earn zero.

Per bed, process qualified entries by descending credit and name for ties. Assign a model to the first group whose leader is within 0.5% at every held-out prediction, using the larger prediction as denominator. Compare directly to the leader to limit chaining. Group budgets are proportional to squared leader credit. In 2.0 registered rounds only the highest-credit qualifying entry per coldkey enters grouping for each bed. Historical v1.8 rounds capped each coldkey within each group separately. Legacy rounds divide directly by squared entry credit. Average shares over eight beds, leaving empty beds unallocated. Identical copies cannot increase the combined budget of an unchanged group. Copies can dilute another member, independent models can coincide, and larger variations can form separate groups. This is not Sybil resistance.

## Reproducible stress study

Run `python pressure_study.py` and compare [the recorded counts](pressure_study.json). The 30 fixed-seed rounds are offline scoring fixtures. They do not represent live network sessions. All 240 known-law fits passed. Reusing the previous round's fitted equations passed 6/240 cases. The old public pipeline expression, straight line and constant each passed 0/240. A 0.1% prediction perturbation qualified and grouped with its source on 240/240. These results cover these policies only. A stale equation is distinct from a replayed signature, which fails round verification.

[Local signed example](evidence/pressure-local.json) · [Simulation](pressure.py) · [Round protocol](contest.py) · [Regression tests](test_contest.py)

## Reproduce the registered v1.1 public-data trial

[Read the numerical audit and its limits](evidence/REVIEW.md) · [Standalone cross-check](evidence/crosscheck.py)

[Signed evidence from testnet subnet 760](evidence/field-2dcb17c205553869.json) · block 8,723,852 · [runner revision](https://github.com/jj199-lab/axiom/commit/50691a4d64f9382e03169327cddd177e4a293f47)

From the repository root after installing the requirements, run these read-only checks. No wallet is required. The last check needs a testnet RPC with historical state.

```bash
sha256sum -c evidence/SHA256SUMS
python fieldlab.py --verify evidence/field-2dcb17c205553869.json
python fieldlab.py --verify-chain evidence/field-2dcb17c205553869.json
```

Three registered hotkeys signed responses through delegated session keys. All share the validator owner's coldkey. Formula qualified on the pipeline with 0.112% mean held-out error. No miner qualified on any of the 22 yacht hulls. The block anchors the roster. The computations ran off-chain and this experiment submitted no weights.

## Run the experimental competition

Use the Python 3.12 setup below. The dashboard starts a local competition and shows a saved testnet observation. **Refresh testnet weights** reads finalized state. Select a series and click any plotted measurement to see individual errors. **Download report** saves a printable HTML analysis. **Evidence JSON** contains the replies for offline verification.

```bash
python fieldlab.py
python fieldlab.py --verify FILE
```

On a configured machine with the axiom validator and three reference hotkeys, use the following commands. Replace FILE with the field JSON path printed by the runner.

```bash
python fieldlab.py --registered
python fieldlab.py --verify-chain FILE
```

The registered command reads the finalized subnet 760 roster and permit, runs the local hotkey workers, saves a validator-signed file, then rechecks the historical roster and hash. It never submits weights. Use **Load signed subnet trial** to inspect the newest saved registered report in the project folder. The browser checks embedded signatures only. The CLI chain check requires historical RPC access. A separate operator running v1.1 can join via --peer-port as described below. The reference keys share an owner. Neither signatures nor registration establish independent operation.

All miners see the training arrays for 23 series. Each signs one commitment covering 23 postfix expressions before revealing. The letter a represents Reynolds number or Froude number, depending on the series. Missing replies score zero. The validator can omit a reply. An experiment has no on-chain rewards. The earlier testnet weight observation concerns synthetic scoring only.

**Public data is not hidden from miners.** Both source files ship with the software. A held-out range tests the evaluation pipeline and does not prove discovery, blind prediction or prior ignorance of measurements.

## Yacht resistance · A second experimental source

[Gerritsma, Onnink and Versluis (1981), Yacht Hydrodynamics, UCI](https://doi.org/10.24432/C5XG7R) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [original file](yacht_hydrodynamics.data). The bundled file is byte-for-byte unchanged. Grouping and metrics are AXIOM transformations. All 308 rows are used without imputation. The five geometry fields identify 22 hulls in first occurrence order. Within each hull predict dimensionless residuary resistance per displacement weight from Froude number. Train on 0.125–0.350, reserve 0.375–0.450 for testing. This gives 220 training measurements and 88 held-out points. This assesses extrapolation in speed for known hulls only.

Each series fits both baselines and uses the pipeline thresholds below. The formula policy uses the existing feature library with a = Froude number and fixed b = c = 1, replaced by literals before submission. Basic uses the existing one-variable regression. Constant uses the first training target. For the pipeline the formula policy uses the manually selected reciprocal feature, basic fits a scaled linear equation and constant uses the first target. No search templates were added.

In the local reference run, no yacht model qualified on any hull. Formula and basic returned nonpositive predictions at some training speeds for all 22 hulls. Their held-out errors remain visible for diagnosis but earn zero. The constant model also failed. The linear and power baselines had 67.724% and 42.600% mean held-out absolute percentage error respectively. Baselines are comparison fits and cannot earn credit. Reported averages include all hulls, or are unavailable if any hull lacks predictions. A model must pass the gates before competing on complexity-adjusted credit. Equal highest credits share the displayed win.

## Experimental benchmark · Total pipeline loss

The following commands describe the retained v1.0 standalone benchmark. Its unsigned report is separate from v1.1 signed competitions.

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

Open http://127.0.0.1:8772/validator.html and select a cell. Export JSON preserves the original nonce. The Testnet round button samples a finalized height for local scoring. Use the CLI below for registered identities. The dashboard never submits weights. Run ./start.sh instead for a fourth local miner that repeats the basic strategy to demonstrate shared credit.

## Verify a synthetic round

```bash
python replay.py example.json
python replay.py evidence.json
python study.py > results.csv
```

Use python verify_round.py FILE for a downloaded report. The verifier reconstructs the tasks and independently tallies signed answers using the shared generator and math primitives. Local signatures only identify session keys. The original checkpoint, video and evidence.json document an earlier prototype. For v0.7 reports use commit ba90b98, and for v0.8 reports use 54f7d88.

## What earns synthetic credit

Each solver receives 12 examples, dimensions and a tolerance for each of eight shuffled tasks. The validator withholds titles, formulas and hidden cases. Input names are permuted. Miners sign a salted commitment to their eight answers before the validator asks anyone to reveal. Each exchange has a three-second deadline. A silent or invalid miner is recorded as unavailable and scores zero; the round still verifies. The validator alone observes this, so the report cannot prove a miner was not censored.

* Two engineering exercises demonstrate unit checks and earn zero.
* Three generated equations require correct dimensions and all 12 public answers before counting exact hidden hits.
* Three normalized regression tasks use unknown slopes and offsets with synthetic multiplicative noise up to ±0.5%. A hit allows 2% error. Credit requires varying predictions and lower error than the public mean predictor. Mean error E averages absolute residuals divided by max(1, absolute target), capped at one per case. Credit is 32 × max(0, 1 − 10E), discounted by 0.5% per token beyond 15. Expressions have at most 25 tokens.

Each task has 24 regular and eight extrapolation checks. Maximum credit is 192. Squared fractional credit sets merit. Miners with identical predictions on credited tasks share the group's maximum merit in proportion to their merits. This caps exact duplicates. Near-duplicates and dilution within a group remain possible.

## Reproducible benchmark

[30 local rounds](benchmark.csv), seeds 0–29, nonce 100 + seed. All 90 replies arrived. Mean credits out of 192 were 188.45 for formula search, 6.40 for basic search and 0 for constant answers. Timings include the response barrier and vary by machine.

The strongest solver shares the generator's candidate families and fits coefficients by least squares. Basic search omits scaling constants and fits individual variables. This measures recovery within a known synthetic family. This synthetic study does not evaluate independent operators or unfamiliar laws.

## Synthetic testnet trial

Owner records show registration at block 8718812, activation at 8718836 and identity at 8719339. The reference hotkeys validator, formula, basic and constant share the axiom wallet. Run on the owner's machine with existing testnet keys.

```bash
python subnet760.py --check
python subnet760.py --preview
```

The preview signs a local report with hotkeys, verifies it against historical testnet data and invokes btcli set-weights with --dry-run only. All registered reference keys, the validator permit and a complete roster are required for preview. No endpoint is advertised. Without --preview the trial stops after saving the report.

For independent verification replace FILE with the saved trial filename.

```bash
python subnet760.py --verify FILE
python subnet760.py --verify-chain FILE
```

Offline verification checks internal consistency against embedded keys. Chain verification additionally requires a testnet node serving both finalized blocks. It checks the original subnet registration, owner, UIDs, activity, permit and block hashes. The anchor hash plus a validator secret determines task generation and nonce. The secret hash is bound into the round commitment and the secret is revealed in the report. Publish the printed hash before miners reply; the code does not do this for you. A validator can still share the secret with a miner. A block two heights later determines hidden cases. The live runner aborts if that target has already finalized before it checks replies. A recording alone cannot prove response timing or rule out a validator choosing a favorable start or discarding runs.

### Optional registered peer

An independently registered operator can run a loopback worker with their own wallet and hotkey.

```bash
python join760.py --wallet mywallet --hotkey myminer --port 8872
```

Use a trusted private tunnel to forward that port to the validator's localhost. Add --peer-port 8872 to the preview, repeating for up to nine peers. No key files need to move. The hotkey signs an ephemeral session binding. The validator checks it against the roster. The transport is a private HTTP prototype with no automatic peer discovery. Keep it off the public internet.

Automated tests use temporary keys and mocked chain snapshots. The separate [finalized testnet observation](subnet760-snapshot.json) at block 8723760 records UID 0 assigning weight 1.0 to UID 1 with no pending commits. The earlier v0.9 trial used synthetic scores. This observation does not establish how those scores were produced or imply any payout. To dry-run a saved signed v0.9 report with the corrected CLI list format use `python subnet760.py --preview-file FILE`.
