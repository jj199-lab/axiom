"""Foreground testnet operator. No chain writes or publishing."""
import argparse
import fcntl
import json
import time
from pathlib import Path
import monitor760
import operator760
import watch760
from contest import ROOT

def decision(state,g,last=None):
    h=watch760.health(g)
    if state['network']!='test' or state['netuid']!=760 or state['block']!=g['block']:
        raise ValueError('Inconsistent testnet snapshot')
    if not h['permit']:return 'permit missing'
    if state['pending']:return 'pending commitment'
    if not state['commit_reveal']:return 'commit-reveal disabled'
    if h['age_blocks']<state['rate_limit']:return 'rate limited'
    if last is not None:
        if g['block']<last:return 'block regression'
        if g['block']-last<g['tempo']:return 'already previewed'
    if not h['active'] or h['remaining_blocks']<=max(2*g['tempo'],h['cutoff_blocks']*3//10):
        return 'due'
    return 'waiting'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--watch',action='store_true')
    p.add_argument('--preview',action='store_true',help='Run a signed local reference round when due')
    args=p.parse_args()
    root=ROOT/'cycles'
    root.mkdir(exist_ok=True)
    lock=(root/'.scheduler.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        raise SystemExit('Scheduler already running in this checkout')
    try:
        return loop(args,root)
    finally:
        lock.close()

def loop(args,root):
    marker=root/'.preview-block'
    last=int(marker.read_text()) if marker.exists() else None
    monitor=watch760.Monitor()
    while True:
        snapshot=[]
        def read():
            s,g=monitor760.observe()
            snapshot.append((s,g))
            return watch760.health(g)
        health,delay=monitor.poll(read)
        status='unknown'
        if health['level']!='unknown':
            status='stalled' if health['stale'] else decision(*snapshot[0],last)
        print(json.dumps(dict(status=status,health=health)),flush=True)
        if status=='due' and args.preview:
            # Never request publication. The operator rechecks chain state after scoring.
            try:
                log=operator760.cycle(root,[],dry_run=True)
                plan=log['plan']
                if log['submitted'] or not log['historical_check'] or '--dry-run' not in log['preview']['argv']:
                    raise ValueError('Unexpected preview')
                last=plan['block']
                tmp=marker.with_suffix('.tmp')
                tmp.write_text(str(last))
                tmp.replace(marker)
                print('\aReview required. Nothing submitted. Absent UIDs:',
                      sorted(log.get('absent_uids',{})),flush=True)
            except Exception as exc:
                print('Preview stopped:',type(exc).__name__,str(exc)[:160],flush=True)
                if not args.watch:return 2
                delay=300
        if not args.watch:return 2 if status=='unknown' else 0
        time.sleep(delay)

if __name__=='__main__':
    raise SystemExit(main())
