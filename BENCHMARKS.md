# AXIOM 2.5 · Experimental benchmarks

Run `python benchmark25.py > results.json` from the repository root after setup. Run `python -m unittest test_benchmark25` to check data integrity, isolation and replay. The [interactive report](https://axiom-760.vercel.app/benchmarks.html) embeds this run. Public data is visible to miners. This tests the evaluation pipeline and cannot establish discovery. No testnet weights or rewards are involved.

## Data attribution

The authors retain copyright. These selected columns in measurements25.csv are separately licensed from the MIT code. We reshaped tables into series,x,y and preserved published precision without interpolation.

- B. Varun Kumar et al. (2023), [Investigation of Thermo-Hydraulic Performances of Artificial Ribs Mounted in a Rectangular Duct](https://doi.org/10.3390/en16114404), Tables 3–4, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reynolds number against Nusselt number or reported friction factor. Each of seven surfaces has nine flows. Smooth or polygonal/trapezoidal ribs, suffix denotes pitch/height. Both responses share 63 configurations. These are rectangular duct experiments.
- Milica Rašić Amon et al. (2021), [Simplified Indirect Estimation of Pump Flow Discharge](https://doi.org/10.3390/w13060796), Table 3, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nine SITRANS F flow readings (dm³/s) against reported total head (m). Excludes the secondary meter and estimated flow.
- Chunli Li et al. (2026), [Vapor–Liquid Equilibrium and Design of Energy-Efficient High-Vacuum Pressure-Swing Distillation for Bio-Based Alcohol/Alkane Separation](https://doi.org/10.3390/separations13050152), Tables A2–A3, CC BY per publisher. Liquid and vapor mole fraction of n-hexanol at 1.0 kPa with n-dodecane (19) or n-tridecane (16). Interior mixtures only. Pure endpoints are fixed by composition and zero is outside the log fit domain.

## How to read the results

Sort by input within series. Train on the first floor(2n/3) pairs, test on the entire upper range. Across 170 responses, 112 train and 58 test. Divide both axes by their first training values except mole fractions, used directly. Baselines use least squares in normalized coordinates or log-log space. Search uses the unchanged science.regress library with b=c=1 and a equal to normalized input, inverted for descending pump and friction curves because the fitter requires nonnegative slope. Predictions return to source units.

Mean absolute percentage error must beat both baselines by more than 1e-12 in fractional units. Each Search error must be at most 5% with 1e-12 numerical tolerance. Predictions must be positive, finite and mole fractions at most one. An invalid comparison withholds credit. Errors remain visible without clipping. Credit for passing series is 100 × (1 − fractional mean error) × (1 − 0.005 × tokens above ten), counting two extra tokens per reciprocal input occurrence.

Zero of 17 series qualified. On pump head the linear fit averaged 0.461% error against Search at 1.772%. Both vapor–liquid series produced out-of-domain predictions for all methods. Small holdouts and shared configurations limit generalization. The older pipeline and yacht benchmarks remain separate.
