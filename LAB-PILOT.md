# Independent pipeline pilot

**Question.** Can a fixed reciprocal Reynolds model estimate high-flow loss more accurately than two simple fits on measurements from a different rig?

Use existing authorized records for one unchanged pipe configuration and fluid regime. No new equipment runs are requested. The lab retains all data. No wallet, GPU, payment or token registration is involved. This is an offline research comparison, not a basis for operational decisions.

1. Appoint a lab custodian. Agree on a dataset, existing comparison method, measurement uncertainty, exclusions and failure criteria before scoring. Prefer at least 15 distinct Reynolds levels for a first pilot. Six is the software minimum. Keep repeats together.
2. Prepare two private CSV files outside the repository with the exact header `Re,K`. Each row needs a positive finite dimensionless Reynolds number and total loss coefficient. Use consistent definitions. Never invent or impute a missing observation. Document exclusions. Sort levels by Re. Reserve the highest third of distinct levels, rounded up, with the custodian. Only lower levels go to the analyst.
3. Use the same revision and Python 3.12 environment on both machines. Follow [setup](MINER.md). The analyst runs the first block with only the training file. Share the revision and printed digest with the custodian in a dated private message before testing.

```bash
git rev-parse HEAD
python labpilot.py /private/low.csv
```

4. The custodian checks the revision, retains the original training file and runs the next command locally. Replace DIGEST with the recorded value. The program checks the training record and fitted parameters, then deterministically refits from training rows and scores the reserved range. Keep both files private.

```bash
python labpilot.py /private/low.csv --test /private/high.csv --expect DIGEST
```

5. Report the first outcome even when it fails or abstains. The candidate must have lower mean absolute percentage error than both baselines and at most 5% error at every held-out point. The lab separately evaluates its incumbent method on the same range. If an input or model is invalid, record the error and stop. Do not tune on the test range.

The digest detects changed inputs or fits. It cannot establish custody, completeness, measurement quality or whether the analyst saw the holdout. Keep an independent dated record. A single pilot does not establish broad accuracy.

## Optional private feedback

With the custodian's permission, share only approved aggregate counts, three error rates, maximum candidate error, qualification, comparison with the incumbent, review minutes, limitations and whether another evaluation would be useful. Agree separately before publishing the lab name or any result. Keep operational data and contact details out of public GitHub issues.

## Invitation

Hello, I’m building AXIOM, a project that compares engineering formulas against measurements outside their training range. Would your lab be open to an offline trial using existing pipe-flow records from one rig? Your team keeps the raw data and reserves the highest flows. We’ll freeze the fit before your team tests it against linear and power-law baselines. I’d appreciate an honest result even if the model fails. Nothing will be published without your permission. Could we arrange a short call to check whether the records are suitable?
