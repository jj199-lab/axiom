# AXIOM v2.3 · 28 December 2026

One external miner competed against three reference miners on testnet 760. Reproduce the [signed round](README.md#reproduce-the-independent-trial) offline. Registered rounds now compare predictions across eight tasks and check rounded coefficients before allocating weight. Previous reports replay under their original rules.

- Relative kept 49.9996% in the eight-copy replay versus 9.9999% under v2.1.
- Across 1,200 synthetic cases, four rounded variants reduced Relative’s baseline share by more than one percentage point in 1,199 cases under v2.2 and zero under v2.3. One case had no qualifiers.
- Run `python study23.py` to reproduce [the study](precision23.json). Open `index.html#precision` for the comparison. Run `python -m unittest discover -v` for the full suite.
- Validator previews reject repeated UIDs, wrong networks and invalid weight totals. Signed requests allow clock drift with a shorter expiry. GitHub reads can fall back to authenticated CLI requests when anonymous reads are limited.

The guest ran v2.1. Later comparisons use simulated entries and no chain transactions. Similar fits can be grouped and copies can still dilute the original author's share. The study does not establish general resistance to coordinated miners. Keep automatic submission disabled.
