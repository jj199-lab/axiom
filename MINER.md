# Join one AXIOM miner trial

Use the same 2.4 revision as the validator. Restart older miners. Keep system clocks synchronized for the 20-second signed requests (30-second maximum future expiry). Allow roughly two minutes plus setup for the two future testnet blocks at the usual pace. Start with the offline rehearsal. No GPU, test TAO, tunnel, existing wallet or registration is needed for this step. Use Linux or Ubuntu under WSL with Python 3.12. Run the commands in a new directory. Review the code before running it.

```bash
git clone https://github.com/jj199-lab/axiom.git axiom-trial
cd axiom-trial
git rev-parse HEAD
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v test_handoff
```

Installation downloads dependencies. The test itself runs locally. It starts three reference miners and one guest using temporary development hotkeys and a simulated chain. It checks signatures, repeated-model credit, a guest receipt and rejection of a same-owner guest. Look for **OK**. Send the revision, OS, Python version and redacted result to the coordinator. Stop here until both sides agree on a time and publication scope.

## Live testnet session

The offline rehearsal runs Search and Relative in separate authenticated guest trials with temporary keys. To choose Relative for a coordinated registered pressure trial, append `--policy relative` to the join760.py command below. Omitting the option keeps Search. Run one policy at a time per hotkey. The launcher performs the usual registration and validator checks. The choice applies to pressure tasks only. Never forward the unsigned local demo.

- Use a dedicated testnet wallet and a distinct coldkey under your control. Keep your hotkey on your own machine. No seeds, passwords, server access or files are needed by the operator.
- Agree before registration that public hotkeys and signed commitments may appear in the public repository. Decide separately whether the completed report, including the submitted expressions, may be published. No reward is promised.
- Check the current cost with the CLI below. If already registered on AXIOM, skip registration. Replace the example wallet and hotkey names with yours. These examples assume the pinned CLI and an existing wallet.

```bash
btcli query subnet --network test --netuid 760 --json
btcli tx burned-register --network test --netuid 760 -w mywallet -H myminer --dry-run
```

Only if you choose to register after reviewing the estimate and have coordinated with the operator, run the second command without --dry-run. That separate transaction spends test TAO. Confirm your public UID and leave the following command running during the session.

```bash
python join760.py --wallet mywallet --hotkey myminer
```

Expect a port and temporary public key. The miner binds to 127.0.0.1. Keep the port private. For an operator-provided, dedicated forwarding-only SSH account, the miner can run this in a second terminal after independently confirming the host fingerprint. Replace the example destination with the agreed host. The validator must have access to that host's loopback port.

```bash
ssh -N -o ExitOnForwardFailure=yes -R 127.0.0.1:8872:127.0.0.1:8872 trial@validator.example
```

This requires an existing SSH endpoint configured to keep remote forwards on loopback. If neither side has one, coordinate another authenticated tunnel first. Do not expose the miner publicly. Stop the tunnel and miner with Ctrl+C after the round.

## Operator checklist

Confirm the forwarded port, participant consent and available registered roster before proceeding. The final command writes public files and previews weights. It cannot submit weights.

```bash
python ready760.py --github
python peer760.py 8872
python operator760.py --registered --peer-port 8872 --min-independent 1 --publish-github jj199-lab/axiom --preview
```

Retain both published URLs, the initial full manifest digest and the guest UID. Replace REPORT, DIGEST and UID_NUMBER below. The first check requires historical chain access. The second is a minimal offline summary for private comparison. A receipt alone cannot prove independent ownership.

```bash
python operator760.py --verify-chain REPORT --expect DIGEST --min-independent 1
python trial_receipt.py REPORT --expect DIGEST --uid UID_NUMBER
```

Record the guest's feedback, failed attempts and reciprocal testing arrangement. A separate operator using the reference formula tests participation and reproducibility. Identical answers can split credit. This trial does not establish discovery or novel model performance.
