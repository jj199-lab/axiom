# AXIOM 1.1 · Registered trial review

**Verdict.** The recorded results reproduce. The evidence supports an off-chain evaluation tied to three registered hotkeys at subnet 760 block 8,723,852. The testnet does not attest to the scientific scores.

This review was performed by the coding assistant that worked on AXIOM. It uses a second implementation of the numerical checks. External peer review and security certification remain open.

## Checks completed

- Matched the public JSON blob to the supplied file and reran all 39 tests.
- Ran the v1.1 offline verifier and historical chain check. All three signed replies, validator signature, session bindings, UID mapping, owner, active status, validator permit and block hash passed. Historical access may require an archive endpoint.
- Read both source tables and independently calculated the dimensionless pipe quantities. Fitted both baselines by NumPy least squares on training rows. Evaluated submitted postfix models using a separate stack evaluator. Matched 1,570 predictions, 450 held-out errors, qualification decisions, credits and winners across 23 series. Numeric checks use relative and absolute tolerances of 1e-10.
- Refit the manually selected reciprocal feature using only the first four pipe rows. The coefficients agree after rounding to four decimals. K = 39.9112 + 563950/Re. The two test errors were 0.0210% and 0.2024%. Mean absolute percentage error was 0.1117%, compared with 0.7461% for power law and 2.2532% for linear regression.
- Each miner exceeded the 5% pointwise limit on at least one test point in **every** yacht series. All three also failed to beat both baselines on every hull. Formula and Basic additionally gave at least one nonpositive prediction on each hull. Removing the positivity gate alone would leave all 22 results unchanged.

## Priorities before broader claims

1. **Trial completeness.** The verifier accepts missing replies with zero credit and the validator selects the roster. A verified report alone cannot establish that every eligible reply was counted. All three listed miners responded here. Publish an expected roster and submission window in advance and reconcile it with independently retained receipts.
2. **Independent operation.** All four hotkeys share a coldkey. Recruit another operator and document participation separately from identity verification. The historical block identifies the roster, not the time of model selection or the source of the model.
3. **Scientific scope.** The data and labels are public. Only two pipeline observations were held out. The reciprocal feature was chosen by hand. Freeze the rules and candidate selection before collecting fresh measurements. Report speed extrapolation separately from performance on new geometries.
4. **Reproducibility.** The primary verifier shares scoring code with the runner and compares exact JSON digests, including floating-point outputs. Keep the signed artifact unchanged. Compare results across environments using an explicit numerical tolerance. The standalone check covers this fixture only and does not authenticate signatures.

## Repeat from the repository root

Use the documented Python 3.12 setup for the main verifier. The standalone check additionally needs NumPy. No wallet, signing or weight submission is involved.

```bash
sha256sum -c evidence/SHA256SUMS
python -m unittest -q
python fieldlab.py --verify evidence/field-2dcb17c205553869.json
python fieldlab.py --verify-chain evidence/field-2dcb17c205553869.json
python -m pip install numpy==2.3.5
python evidence/crosscheck.py
```
