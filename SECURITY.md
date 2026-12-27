# AXIOM security reporting

Report suspected security defects privately to the repository owner. Use GitHub's **Report a vulnerability** control if enabled, or request a private contact through the hackathon group without disclosing the defect. Include the revision, affected component, impact and a minimal reproduction using dummy data. Keep wallet contents, access tokens and service endpoints private.

## Miner boundary

Use a dedicated testnet wallet. Never share a seed, signing file, password or SSH account. The miner signs its temporary session identity locally. The validator sees the public identity, sealed commitments and answers. Registered workers require the pinned validator signature for session binding, commits and reveals. The local simulation remains unauthenticated. Review [the remaining risks](REMEDIATION.md). Keep it on loopback, use an authenticated private tunnel, and stop both processes when the test ends.

Keep private data outside the checkout. Ignore rules reduce accidental staging but cannot protect already tracked files or forced additions. Inspect staged filenames and diffs before pushing. If a credential is published, treat it as compromised and follow the issuer's recovery process immediately. Removing the file alone cannot recall prior copies.
