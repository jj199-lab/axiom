# AXIOM validation and operating costs

28 December 2026 · Python 3.12.16 · Linux · AMD EPYC 9V74 as reported by the runtime

**Scope.** This is a project-run evaluation of public measurements and local compute. No outside lab has supplied a new blind dataset for this report. The independent miner trial tested simulated pressure tasks separately. These experiments do not establish customer demand, safety or profitability.

## Pipeline measurements

All six source rows match [Santos-Ruiz et al., Table 1](https://doi.org/10.3390/mca25030056) (CC BY 4.0). Fit on the four lowest Reynolds numbers. Test the highest two, at 2.9531 and 3.2562 L/s. Predict dimensionless loss coefficient K. Compare the existing reciprocal Reynolds fit with raw linear and log-log power-law fits. The candidate must beat both mean absolute percentage errors and stay within 5% at every test point. Complexity reduces credit above ten tokens.

| Lower-flow row omitted | Linear MAPE | Power law MAPE | Candidate MAPE |
|---|---:|---:|---:|
| None | 2.2532% | 0.7461% | 0.1117% |
| 1 | 1.2886% | 0.4142% | 0.1054% |
| 2 | 2.2810% | 0.7341% | 0.1089% |
| 3 | 1.9450% | 0.6248% | 0.1331% |
| 4 | 3.8235% | 1.2422% | 0.0885% |

Worst original candidate error was 0.2024%. The four sensitivity runs refit every method on only three lower rows. All reuse the same two test measurements. They test dependence on individual training points, not independent replication. The observations are public and the equation family was already selected.

## Where the model failed

[UCI Yacht Hydrodynamics](https://doi.org/10.24432/C5XG7R) (CC BY 4.0) includes 22 hulls with 14 speeds each. Per hull, fit ten lower speeds and hold out four higher ones. No miner qualified on any hull. Search and Basic each produced nonpositive output somewhere among the evaluated inputs on all 22 hulls. Even though the scorer records a 60.62% diagnostic MAPE for Search, its models are invalid. Power law achieved 42.60% MAPE versus 67.72% for linear. There is no basis here to claim general engineering accuracy.

## Compute and scaling

Each configuration had one warm-up and 20 timed repetitions. Wall p95 is the 19th smallest observation. CPU includes the parent and reaped child processes. Raw timings and outcomes are in [validation28.json](validation28.json).

Three newly launched local miners completed signed pressure rounds with 8 tasks and 32 holdout checks per task per miner. Each run includes startup, loopback exchange, verification and shutdown. Median wall time was **0.740 s**, p95 **1.125 s**, median aggregate CPU **0.825 s**. Median compact JSON size was 18,581 bytes. These local rounds use local rules and fresh random tasks.

| Simulated entries | Median scoring time | p95 |
|---:|---:|---:|
| 4 | 22.1 ms | 27.3 ms |
| 8 | 36.5 ms | 58.4 ms |
| 12 | 58.4 ms | 67.4 ms |
| 24 | 116.5 ms | 176.0 ms |
| 48 | 269.8 ms | 455.9 ms |

The second test isolates pressure.score with round-v4, fixed tasks and precomputed answers. It repeats Search, Relative, Basic and Constant under distinct simulated owners. This favors grouping. It excludes attribution review, networking, signatures, miner fitting and chain reads. The current operator accepts at most nine external peers plus three references. Counts above twelve test scoring only. They do not demonstrate 48 connected miners or worst-case scaling.

## Economic assumptions

At 1,000 rounds of the median local workload, CPU demand is about 0.229 CPU-hours and compact reports total about 18.6 MB. Multiply 0.229 by an assumed CPU-hour price. At an illustrative $0.10 per CPU-hour the compute component is $0.023 per 1,000 rounds. This excludes idle capacity, storage overhead, RPC, bandwidth, support, miner compensation and validator operations. It is not an invoice.

For an always-on service a different model applies. An illustrative $0.05 per instance-hour for 720 hours costs $36 per month before other costs. At 100 completed reports that is $0.36 per report for the instance alone. Do not add the CPU-only estimate when CPU is already included. A registered round targets block +10 and waits for chain data. Local timing cannot predict end-to-end testnet throughput.

The first commercial test is a private comparison report for a hydraulics lab. Measure staff review time, error relative to the lab's existing method, repeat demand and willingness to pay. A sustainable fee must cover hosting, operations, miner costs and review time without assuming token appreciation. No paid pilot or price has been validated.

## Reproduce

From the repository root in the [Python environment](MINER.md), run the following commands. Timings vary by host.

```bash
python pilot.py
python sensitivity28.py
python validation28.py > my-validation.json
python -m unittest -v test_labpilot
```

[Run a private lab pilot](LAB-PILOT.md) · [Data attribution](NOTICE.md)
