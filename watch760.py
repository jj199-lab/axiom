"""Read-only, foreground testnet activity alerts."""
import argparse
import asyncio
import json
import time

def health(g):
    if (g['netuid'],g['name'],g['network_registered_at'])!=(760,'AXIOM',8718812):
        raise ValueError('Unexpected subnet')
    i=g['hotkeys'].index(g['owner_hotkey'])
    age=g['block']-g['last_update'][i]
    cutoff=g['activity_cutoff']
    if age<0 or cutoff<=0:raise ValueError('Unexpected activity data')
    remaining=cutoff-age
    level=('permit missing' if not g['validator_permit'][i] else
           'inactive' if not g['active'][i] else 'cutoff exceeded' if remaining<0 else
           'warning' if remaining<=max(2*g['tempo'],cutoff//5) else 'ok')
    return dict(block=g['block'],level=level,age_blocks=age,cutoff_blocks=cutoff,
                remaining_blocks=remaining,active=g['active'][i],permit=g['validator_permit'][i])

def check():
    import subnet760
    g,_=asyncio.run(asyncio.wait_for(subnet760.snapshot(),60))
    return health(g)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--watch',action='store_true')
    args=p.parse_args()
    while True:
        try:
            state=check()
            print(('' if state['level']=='ok' else '\aALERT ')+json.dumps(state),flush=True)
        except Exception as exc:
            print('Health unknown:',type(exc).__name__,flush=True)
            if not args.watch:raise SystemExit(2)
        if not args.watch:break
        time.sleep(60)
