"""AXIOM 3.1. Testnet only. Default invocation is a single preview."""
import argparse
import fcntl
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time

OWNER = '5CfXJsNAaNxo5k1mAFYV5kqsGF9FTrvAzbgStsHWvTqozebq'
ROOT = Path(__file__).resolve().parent / 'cycles'
HOME = Path.home() / '.local/state/axiom760'
INTERVAL = 21600


def guard(ok, why):
    if not ok:
        raise ValueError(why)


def write(path, data):
    tmp = path.with_suffix('.tmp')
    with tmp.open('w') as stream:
        json.dump(data, stream, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def check(s, g):
    i = s['validator_uid']
    guard((s['network'], s['netuid'], g['netuid'], g['name'], g['network_registered_at'])
          == ('test', 760, 760, 'AXIOM', 8718812), 'Wrong subnet')
    guard(g['owner_hotkey'] == g['hotkeys'][i] == OWNER and g['validator_permit'][i],
          'Owner or permit mismatch')
    guard(s['block'] == g['block'] >= s['last_update'] == g['last_update'][i]
          and g['activity_cutoff'] > 0 and s['commit_reveal'], 'Unsafe snapshot')


def due(s, g, now, last=0):
    age = s['block'] - s['last_update']
    return (not s['pending'] and age >= s['rate_limit']
            and (age >= min(1800, g['activity_cutoff'] // 2)
                 or (last > 0 and now - last >= INTERVAL)))


def verify(s, job):
    tx = s['transaction']
    guard(tx['success'] and tx['id'] == job['tx'] and tx['signer'] == OWNER,
          'Unexpected transaction')
    if tx['still_pending'] or s['pending']:
        return False
    guard(s['last_update'] == int(job['tx'].split('-')[0]), 'Unexpected update block')
    actual = {int(k): float(v) for k, v in s['weights'].items() if v}
    total = sum(actual.values())
    expect = dict(zip(job['uids'], job['weights'], strict=True))
    guard(actual.keys() == expect.keys() and total > 0 and
          all(math.isclose(actual[k]/total, w, abs_tol=2/65535) for k,w in expect.items()),
          'Revealed vector mismatch')
    return True


def command(log, p):
    guard(log['status']=='complete' and log['historical_check'] and not log['submitted']
          and log['commit']==p['commit'] and not log['missing_replies']
          and not log['attribution']['review'], 'Incomplete or flagged round')
    guard(p['network']=='test' and p['netuid']==760 and p['version']==0
          and len(p['uids'])==len(p['weights'])>0 and len(set(p['uids']))==len(p['uids'])
          and all(type(i) is int and i>0 for i in p['uids'])
          and all(0<w<=1 for w in p['weights'])
          and math.isclose(sum(p['weights']),1,abs_tol=1e-9), 'Invalid allocation')
    cmd=['btcli','tx','set-weights','--network','test','--netuid','760','-w','axiom',
         '-H','validator','--uids',','.join(map(str,p['uids'])),
         '--weights',','.join(map(str,p['weights'])),'--version-key','0']
    guard(log['preview']['argv']==cmd+['--dry-run'], 'Plan changed after preview')
    out=' '.join(log['preview']['output'].split())+' '
    guard(OWNER in out and re.search(r'est\. fee\s+τ0\.0+\s',out)
          and 'timelocked commit' in out, 'Unexpected fee, signer or path')
    return cmd+['--yes']


def audit_allocation(report, plan, before, after):
    """Rebuild the vector independently of operator760.plan after report verification."""
    guard(before['hotkeys'] == after['hotkeys'] and
          before['activity_cutoff'] == after['activity_cutoff'],
          'Roster or cutoff changed during round')
    scores = report['results']
    ids = report['manifest']['network']['uids']
    guard(report['commit'] == plan['commit'] and scores['unallocated'] == 0,
          'Report commitment or budget mismatch')
    expected = {}
    for name, row in scores['board'].items():
        weight = row['share']
        guard(type(weight) in (float, int) and 0 <= weight <= 1, 'Invalid share')
        if weight == 0:
            continue
        uid = ids['formula' if name == 'search' else name]
        guard(type(uid) is int and 0 < uid < len(after['hotkeys']) and
              uid not in expected and row['qualified'] > 0, 'Ineligible recipient')
        expected[uid] = weight
    guard(expected and sorted(expected.items()) ==
          list(zip(plan['uids'], plan['weights'], strict=True)), 'Allocation mismatch')


def submit(folder, cmd, p):
    # Persist intent before signing. A crash or ambiguous response blocks further sends.
    path=folder/'pending.json'
    guard(not path.exists(), 'Unresolved prior send')
    job=dict(commit=p['commit'],uids=p['uids'],weights=p['weights'],started=int(time.time()))
    write(path,job)
    reply=subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=180, check=True)
    write(folder/(p['commit']+'.receipt.json'),dict(stdout=reply.stdout,stderr=reply.stderr))
    ids=re.findall(r'\bextrinsic\s+(\d+-\d+)\b',reply.stdout)
    guard(len(ids)==1, 'Unclear receipt. Reconcile pending.json manually')
    job['tx']=ids[0]
    write(path,job)
    return job


def tick(folder, live=False, once=False, peers=()):
    import monitor760 as monitor
    import operator760 as op
    ledger=folder/'status.json'
    old=json.loads(ledger.read_text()) if ledger.exists() else {}
    path=folder/'pending.json'
    job=json.loads(path.read_text()) if path.exists() else None
    guard(job is None or job.get('tx'), 'Uncertain send. Inspect chain before manual recovery')
    s,g=monitor.observe(job['tx'] if job else None)
    check(s,g)
    now=int(time.time())
    guard(s['block']>=old.get('block',0), 'Block regression')
    advanced=now if old.get('block')!=s['block'] else old['advanced']
    guard(0<=now-advanced<600, 'Stalled chain or clock jump')
    remaining=g['activity_cutoff']-(s['block']-s['last_update'])
    status=dict(old,checked=now,advanced=advanced,block=s['block'],last_update=s['last_update'],
                remaining=remaining,active=g['active'][s['validator_uid']],permit=True,
                registered=len(g['hotkeys']),mode='testnet' if live else 'preview',
                phase='waiting',pending=len(s['pending']))
    if job:
        if verify(s,job):
            status.update(phase='verified',verified_tx=job['tx'],last_send=job['started'])
            write(folder/(job['tx']+'.json'),dict(job,verified_at=s['block']))
            write(ledger,status)
            path.unlink()
        else:
            status.update(phase='awaiting reveal')
            guard(now-job['started']<10800,'Reveal overdue')
    elif s['pending']:
        status.update(phase='existing commitment')
    elif once or due(s,g,now,old.get('last_send',0)):
        if not live and not once and now-old.get('preview_at',0)<INTERVAL:
            status.update(phase='preview cooldown')
        else:
            log=op.cycle(ROOT,list(peers),dry_run=True,minimum=len(peers))
            report=op.bundle(ROOT/log['utc']/log['report'],log['commit'])
            fresh,graph=monitor.observe()
            check(fresh,graph)
            guard(fresh['block']>s['block'] and fresh['last_update']==s['last_update'],
                  'Chain stalled or concurrent submission')
            p=op.plan(report,fresh,graph)
            audit_allocation(report,p,g,graph)
            cmd=command(log,p)
            status.update(phase='preview complete',preview_at=int(time.time()),
                          round_id=p['commit'],external=log['external_coldkeys'],
                          qualified={k:v['qualified'] for k,v in log['board'].items()})
            if live:
                guard(due(fresh,graph,now,old.get('last_send',0)), 'No longer due')
                guard(0 <= time.time()-now < 600, 'Round exceeded freshness window')
                job=submit(folder,cmd,p)
                status.update(phase='submitted',last_send=job['started'],submitted_tx=job['tx'])
    status['next_block_estimate']=status['last_update']+min(1800,g['activity_cutoff']//2)
    write(ledger,status)
    return status


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--watch',action='store_true')
    parser.add_argument('--submit-testnet-760',action='store_true')
    parser.add_argument('--peer-port',type=int,action='append',default=[])
    args=parser.parse_args()
    live=args.submit_testnet_760
    os.environ['NO_COLOR']='1'
    if live and not args.watch:
        parser.error('Live mode requires --watch')
    os.umask(0o077)
    HOME.mkdir(parents=True,exist_ok=True)
    with (HOME/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        loop(args,live)


def loop(args,live):
    delay=60
    last_alarm=0
    while True:
        try:
            status=tick(HOME,live,not args.watch,args.peer_port)
            alert=not status['active'] or status['remaining']<1500
            print(('\aALERT ' if alert else '')+json.dumps(status),flush=True)
            delay=60
        except Exception as exc:
            if not args.watch:
                raise
            print('\aALERT',time.ctime(),type(exc).__name__,
                  str(exc)[:140] if isinstance(exc,ValueError) else 'Check connectivity and local logs',flush=True)
            delay=min(600,delay*2)
            alert=True
        if not args.watch:
            return
        if alert and time.time()-last_alarm>1800:
            last_alarm=time.time()
            if os.environ.get('WSL_DISTRO_NAME') and os.environ.get('AXIOM_WINDOWS_USER'):
                try:
                    subprocess.run(['msg.exe',os.environ.get('AXIOM_WINDOWS_USER',''),'/time:30','AXIOM 760 needs attention. Check the validator terminal.'],
                                   capture_output=True,timeout=5)
                except (OSError,subprocess.TimeoutExpired):
                    pass
        time.sleep(delay)


if __name__=='__main__':
    main()
