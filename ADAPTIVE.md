# AXIOM 2.7 · Adaptive miner

[Interactive report](https://axiom-760.vercel.app/adaptive.html) · [Recorded output](website/adaptive27.json) · [Data attribution and licenses](BENCHMARKS.md)

Run `python adaptive27.py > replay.json` from the repository root after setup. Run `python -m unittest test_adaptive27` to check the recorded output and held-out isolation. Serve website with `python -m http.server 8000 --bind 127.0.0.1 --directory website` and open /adaptive.html.

## Protocol

Use the full training stage of [study 01](RESEARCH.md). Sort each series by input, train on the lowest floor(2n/3) observations, reserve the rest. Scale both axes by the first training pair except for the mole fractions, which use unit scales. For normalized input a, fit intercept plus slope times one of a, 1/a, a², 1/a², a/(1+a), a²/(1+a²). Use least squares and round the magnitudes of both coefficients to four decimal places using the existing rational encoder. Both slope signs are allowed.

Starting with two rows, predict the next training response, add that observation and repeat. Reject features with invalid validation predictions or unrepresentable fits. Choose lowest mean absolute percentage error, then shortest postfix expression, then lexical feature order. Refit on all training rows. If none survive, abstain. No held-out input or target enters model selection. Unlike Search, this implementation changes the feature set, sign handling and selection criterion together. Results cannot isolate their individual effects.

Keep the previous physical checks, strict baseline gate, 5% pointwise tolerance and token penalty. Use identical test rows and baseline fits. No live protocol, weights or default miner changes.

## Interpretation

Adaptive qualified twice and Search zero times. Among 15 series with valid predictions from both, Adaptive had lower error on six. All six ribbed heat transfer cases deteriorated. Smooth duct friction improved from 8.58% to 3.60% against 3.85% for the power law. Pump head passed by only about 0.00013 percentage points against linear, using a rounded linear fit. Treat this as a numerical near-tie. Invalid mixture baselines prevent qualification even when Adaptive predicts physically plausible fractions.

We had already inspected these public holdouts. The experiment tests the pipeline and does not prove discovery. A future comparison should freeze the selection rule before obtaining independent data. No equal compute budget was imposed.
