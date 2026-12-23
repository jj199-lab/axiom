import json,sys
from verify_round import check
a=check(sys.argv[1])
if a.get('version')==7:
    from lab import run,services
else:
    from legacy import run,services
with services() as ports:
    z=json.loads(json.dumps(run(ports,a['seed'],a['height'],a['nonce'],a.get('prior',[]))))
for data in (a,z):
    for miner in data["miners"]:
        miner.pop("ms",None)
        miner.pop("receipt",None)
if a['tasks']!=z['tasks'] or a['miners']!=z['miners']: raise SystemExit('Replay diverged')
print('Tasks, checks and simulated weights match')
