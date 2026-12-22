import json,sys
from lab import run,services
a=json.load(open(sys.argv[1]))
if len(a['miners'])!=3: raise SystemExit('Replay supports three built-in miners only.')
with services() as ports:
    z=json.loads(json.dumps(run(ports,a['seed'],a['height'],a['nonce'],a['prior'])))
for data in (a,z):
    for miner in data["miners"]:
        miner.pop("ms",None)
        miner.pop("receipt",None)
if a['tasks']!=z['tasks'] or a['miners']!=z['miners']: raise SystemExit('Replay diverged')
print('Tasks, checks and simulated weights match')
