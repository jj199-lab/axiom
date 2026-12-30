# AXIOM · Build a Subnet · Bittensor testnet 760

[Guided walkthrough](https://axiom-760.vercel.app/?tour=1) · [Captioned video](AXIOM-v3-demo.mp4) · [Signed trial](evidence/independent/a10751fd36e8c6d2.report.json)

## Can a low-flow equation predict high-flow losses?

A pump test engineer has measurements from one operating range and needs to decide whether an equation is worth testing at higher flows. AXIOM asks competing miners for equations, checks their predictions on withheld inputs and records how they performed. Engineers can inspect the equations, errors and baseline comparisons. This research prototype cannot certify equipment or safe operating limits.

## Why Bittensor?

Testnet supplies registered miner identities, finalized blocks for challenge generation and a way to publish validator weights. Independent operators can try different modeling strategies against the same task. The test for decentralization is whether the network finds a better equation than a single solver under comparable cost. That economic advantage remains unproven.

## Evidence and limitations

- On December 27, an independent operator ran Relative against three reference miners. Search and Relative each passed eight simulated pressure tasks. The archived round proposed roughly equal shares for these two miners. The operator did not submit those weights.
- We replayed the signed responses with eight extra hypothetical owners copying Search. Relative fell from 49.9996% to 9.9999% under the original rule. The later shared budget restored 49.9996% on this fixture. Current safeguards also flag identical complete prediction vectors across owners for review. They cannot prove authorship or prevent every form of collusion.
- In a separate offline study, Adaptive qualified on two of 17 public series. Its pump result was a near-tie with a linear fit. The data were public and previously inspected. No claim of blind discovery follows.

## Verify the trial

From a Python 3.12 environment in the repository root install the dependencies in requirements.txt, then run:

```bash
python replay760.py
python replay760.py --chain
```

The first command checks the pinned commitments, signatures and scores offline. The second also checks the historical testnet identities and block hashes. Neither requires a wallet. The expected commitment is `a10751fd36e8c6d2b4522c859e17f83b0ea0316f70c2f4643649c3caa5fdc52e`. Compare the [original publication](https://github.com/jj199-lab/axiom/commit/3f541293680a48bd7f4a551c41f5ee54aaa80d45). Run `python ready760.py` separately for current activity.

## First customers and business model

Start with pump testing facilities and process engineering consultancies that already record pressure loss. Recruit three engineers through direct outreach, equipment testing groups and the public pilot invitation. A custodian keeps high-flow data private. Freeze the candidate before scoring. Compare every prediction against the incumbent workflow and two simple fits, and record review time and failure cases.

We will seek two completed evaluations and one repeat request before offering a paid pilot. A fixed fee would cover a report for one rig and fluid regime. Recurring validation could follow when equipment or data change. No paid customers or independently held results are claimed.

The current operator supports three reference miners and up to nine guests. Before a mainnet launch, measure end-to-end costs including remote miners and RPC, repeat the revised policy with several independent operators, test near-duplicates, and verify that customers will pay more than delivery costs. The [scaling measurements](VALIDATION.md) isolate local work. [Pilot protocol](LAB-PILOT.md) · [Security limitations](REMEDIATION.md)

## Decision evidence

**First buyer.** A pump test lab manager reviewing repeated acceptance curves for a single rig. The proposed purchase is a reproducible exception report with predictions, residuals and a documented reason to keep or review the incumbent. A spreadsheet remains the practical alternative. The pilot needs to measure review minutes saved, error changes, failed fits and repeat requests. No field validation or savings are claimed.

**Try the workflow.** [Pump review](https://axiom-760.vercel.app/pump.html) fits six public points and tests the three highest flows. Squared-flow mean absolute percentage error was 0.364% against 0.461% linear and 1.394% power. A 0.096 percentage point edge on three points may be immaterial. This fixed curve is an offline example selected retrospectively. Use the private mode with a lab-held digest and incumbent predictions before claiming a prospective improvement. The signed pressure trial remains separate.

**What gets rewarded.** Miners commit before the simulated held-out pressure challenges are revealed. Accuracy, complexity and duplicate checks determine the proposal. The validator checks the proposed recipients and weights again before signing. The [copy sweep](integrity_study.py) runs ten deterministic simulated rounds with 1, 2, 4 or 8 exact Search copies, under shared or separate owners. Relative's proposed share changed by zero in 80 scenarios. All 40 cross-owner scenarios triggered review. Review stops automatic submission, so a copy can still disrupt availability. These cases do not measure independent participation, establish authorship or cover adaptive collusion.

**Pilot economics, illustrative USD assumptions.** Offer a single-rig review at $75. At one hour of review at $35, $5 for computing and $10 for miner evaluation, contribution would be $25 before overhead and acquisition. At two hours it becomes a $10 loss. With $100 of monthly fixed costs, four one-hour reviews would cover that overhead. At 10 labs buying two reviews monthly, gross monthly sales would be $1,500. This is a planning scenario, not market size, revenue or evidence of willingness to pay.

**Decision gates.** Recruit through pump testing associations and direct lab outreach. Run two independently held trials, log all failures, and require a repeat request before charging. Compare cost per qualifying model against one local fit on the same data and budget. Keep the simple fit if the competition adds no value. Before mainnet require several independently controlled miners across repeated rounds, a tested appeals path for duplicate flags, an external security review and positive measured contribution after all delivery costs. Trial subsidies and proposed evaluation fees are separate from testnet weights.
