"""Optional public telemetry. Only send whitelisted metrics on explicit request."""
import argparse
import base64
import json
import subprocess
import time
from continuous760 import HOME, guard, write

API='repos/jj199-lab/axiom/contents/health760.json'
BRANCH='validator-status'


def summary(status,history,now):
    guard(0<=now-status['checked']<600 and 0<=now-status['advanced']<600,'No fresh observation')
    data={k:status[k] for k in ('checked','block','last_update','remaining','active','permit',
                                'registered','mode','phase','next_block_estimate','pending')}
    for key in ('preview_at','external','verified_tx'):
        if key in status:
            data[key]=status[key]
    if 'qualified' in status:
        data['qualified']=sorted(int(n) for n in status['qualified'].values())
    samples=[v for v in history if now-86400<v[0]<=now]
    if not samples or now-samples[-1][0]>=900:
        samples.append([now,status['active']])
    data['samples']=samples[-96:]
    return data


def publish(data):
    cmd=['gh','api',API]
    blob=json.loads(subprocess.check_output(cmd+['--method','GET','-f','ref='+BRANCH],timeout=25))
    payload=dict(branch=BRANCH,message='AXIOM 760 observation [skip ci]',sha=blob['sha'],
                 content=base64.b64encode(json.dumps(data).encode()).decode())
    subprocess.run(cmd+['--method','PUT','--input','-'],input=json.dumps(payload),text=True,
                   timeout=30,check=True,stdout=subprocess.DEVNULL)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    args=p.parse_args()
    hist=HOME/'samples.json'
    while True:
        try:
            history=json.loads(hist.read_text()) if hist.exists() else []
            data=summary(json.loads((HOME/'status.json').read_text()),history,int(time.time()))
            print(json.dumps(data),flush=True)
            if not args.publish:
                return
            publish(data)
            write(hist,data['samples'])
        except Exception as exc:
            if not args.publish:
                raise
            print('Status feed unavailable',type(exc).__name__,flush=True)
        time.sleep(900)


if __name__=='__main__':
    main()
