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

class Monitor:
    """Track finalized block progress with a monotonic clock across RPC failures."""
    def __init__(self):
        self.high=None
        self.advanced=None
        self.failures=0

    def poll(self,read=check,clock=time.monotonic):
        try:
            state=read()
            block=state['block']
            now=clock()
            if self.high is not None and block<self.high:
                raise ValueError('Finalized block regressed')
            if self.high is None or block>self.high:
                self.high,self.advanced=block,now
            lag=int(now-self.advanced)
            state=dict(state,unchanged_seconds=lag,stale=lag>=180,
                       recovered_after_errors=self.failures)
            self.failures=0
            return state,60
        except Exception as exc:
            self.failures+=1
            wait=min(60,5*2**min(4,self.failures-1))
            return dict(level='unknown',error=type(exc).__name__,
                        consecutive_errors=self.failures,last_good_block=self.high),wait

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--watch',action='store_true')
    parser.add_argument('--json',action='store_true',help='One JSON object per observation')
    args=parser.parse_args()
    monitor=Monitor()
    while True:
        state,wait=monitor.poll()
        code=2 if state['level']=='unknown' else int(state['level']!='ok' or state.get('stale',False))
        state.update(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),exit_code=code)
        if args.watch:
            state['next_check_seconds']=wait
        print(('' if args.json or not code else '\aALERT ')+json.dumps(state),flush=True)
        if not args.watch:
            return code
        time.sleep(wait)

if __name__=='__main__':
    raise SystemExit(main())
