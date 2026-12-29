# AXIOM 2.6 · Does the early leader hold up?

[Explore the results](https://axiom-760.vercel.app/research.html) or inspect [the recorded run](website/research26.json). After normal project setup run `python research26.py > replay.json` and `python -m unittest test_research26`. Use `python -m http.server 8000 --bind 127.0.0.1 --directory website` to view the recorded page at /research.html.

## Design

The [v2.5 data and attribution](BENCHMARKS.md) apply. For each series sort by ascending input. Reserve the last ceil(n/3) rows for every evaluation. With t training rows available, use the first floor(t/2), floor(3t/4), then all t. Unused rows remain outside the early fits. Thus both sample count and input coverage change. This is an extrapolation study, not an estimate of the independent effect of sample size.

Linear and Power use the existing least-squares fits. Basic and Search call the same science.regress with full disabled and enabled respectively. Search evaluates the original feature library. Both use the v2.5 input transformation and complexity penalty. No search expansion or subnet update. All methods receive the same observations. Median CPU time is measured for fitting alone with process_time_ns after one warm-up, nine repetitions in rotating order, including miner feature preparation and excluding prediction, shared scaling and I/O. Recorded samples use microseconds. Timing is machine dependent and descriptive. No equal-time budget was enforced. Repetitions measure timing variation, not independent scientific replicates.

## Interpretation

The leader has the lowest physically valid held-out mean absolute percentage error. Ties within 1e-12 fractional error count together. A switch means early and full sets of leaders have no overlap. Five of 15 comparable series switched. Two mixture series lacked valid leaders at full training. Duct responses share configurations and the small series are not independent. No population-level inference follows.

For polygonal ribs at pitch/height 10, friction Power error was 15.144% versus Linear at 29.710% early. With six training rows Linear reached 5.529% versus Power at 11.907%. All three test points were identical across stages. Lowest error alone does not earn credit. Each miner must pass the existing 5% pointwise gate and outperform both valid baselines. Both miners can fail.

These public holdouts have been inspected. They support pipeline comparisons, not blind discovery or evidence of commercial demand. Freeze future changes before testing on a new independent dataset.
