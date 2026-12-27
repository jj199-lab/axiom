# AXIOM 2.0 security review

This is a maintainer response to the 27 December 2026 review of 8bb2d2e. It covers the pressure competition on testnet 760. No new chain submission path is enabled. The browser illustration, historical replay and separate research scripts are outside the new allocation policy.

| Audit item | Change and scope | Regression coverage |
|---|---|---|
| 1. Multiple entries | For each case, retain the best qualifying entry per coldkey before similarity grouping. Break equal credit by role name. Other entries keep diagnostic credit and receive zero share. The local lab has no chain ownership data. | test_security_v2 tests one, two, four and eight entries across groups. test_v18 checks historical allocation. |
| 2. Missing replies | Keep signed seals and missing receipts. A nonresponding role receives zero. A case with no qualified model stays unallocated. Preview still refuses partial weight mass. | test_contest and test_security_v2 cover absent commits, absent reveals, legacy behavior and empty cases. |
| 3. Unconnected registrations | Bind the roster size, connected UIDs and absent UIDs to the signed manifest. Verify the partition against historical state. An absent UID gets zero. The owner validator, permit and three reference workers remain required. An explicit independent-participant minimum still applies. | test_contest exercises a disconnected registration. test_handoff checks a responding guest and owner changes. |
| 4. Validator discretion | Partial mitigation. Before training, commit the secret digest, roster and future block schedule. Combine the secret with the finalized hash at anchor + 5 for training. Use anchor + 10 for holdout. Replay checks all three hashes against the chain when requested. | test_handoff uses different mocked block hashes and checks mismatch rejection. |
| 5. Miner requests | Registered workers verify validator hotkey signatures for binding, commit and reveal. Each envelope covers the operation, body, session key, single-use token and 30-second expiry. Identity discovery is read-only. Unsigned local demos are for loopback use only. | test_security_v2 checks signature, scope, expiration and reuse. test_handoff uses actual temporary signing keys. |
| 6. Dashboard | Reject unexpected, absent or repeated Host headers. Apply a five-second socket timeout. Keep loopback binding and the custom POST header. | test_security_v2 checks both expected hosts and rejection of an unrelated host. |
| 7. Session lifetime | A fresh validator nonce, session public key, validator address and block range are bound by the registered miner for each pressure round. Identity discovery alone cannot enroll a miner. Historical replay checks the original window and does not require the current block to fall inside it. | test_security_v2 and test_handoff check binding context and signed participation. |
| 8. Offline trust | Both pressure CLIs distinguish consistency from historical registration. Obtain the digest independently before running chain verification. | test_contest and test_operator cover digest mismatch, replay and altered evidence. |

## Remaining limits

A coldkey is an account, not proof of a unique person. One operator can control several coldkeys. Multiple models may increase the chance of submitting a better model. Neither a high score nor a signature proves scientific discovery.

An operator can choose participants, suppress a reply, or abandon an unfavorable run. A signed absence records the validator's account of events. It cannot establish who caused the absence. A publication failure stops the configured publication path. Local cycle logs record failures, but an operator can delete local files. The optional GitHub publisher writes manifests and seals only. It cannot establish complete independent publication or prove timing by itself.

For a witnessed trial, agree on publication scope first. Have an independent observer retain the manifest digest before the training block, the sealed record before the holdout block, and a completion or failure entry for every observed commitment. Reconcile that log with validator records. No external witness is provisioned in this release. Keep automated submission disabled. Seek independent review before any mainnet consideration.

## Reproduce

Use Python 3.12 in an isolated environment. The suite uses local processes, development keys and mock chain responses. These checks do not establish live network behavior.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
sha256sum -c evidence/SHA256SUMS
python operator760.py --verify evidence/cycle14/f420b933d73efd33.report.json --expect f420b933d73efd33e3f884a8b096ddb96c2091db9f800d54ef8b4c6bc9cdefb8
pipx run pip-audit -r requirements.txt
```

For a new registered report, replace REPORT and DIGEST with the report path and an independently retained manifest digest. This requires historical testnet RPC access.

```bash
python operator760.py --verify-chain REPORT --expect DIGEST --min-independent 1
```

The archived four-owner-key demonstration cannot satisfy a one-independent-responder requirement. The CI workflow runs tests, checksums and dependency auditing with read-only repository permissions.
