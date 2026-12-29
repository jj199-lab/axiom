"""Bounded validator cycles. Only calls btcli with --dry-run."""
import argparse
import asyncio
import datetime
import json
import math
from pathlib import Path
import resource
import subprocess
import time
from urllib.parse import urlparse
from urllib.request import urlopen
import contest
import monitor760
from contest import require
from wire import digest

def store(path,value):
    with path.open('x') as f:
        json.dump(value,f,indent=2,allow_nan=False)
        f.write('\n')

def stages(report):
    fields=['manifest','commit','precommit']
    return {'manifest':{k:report[k] for k in fields},
            'sealed':{k:report[k] for k in fields+['seals','barrier']}}

ARCHIVE_PIN = 'a10751fd36e8c6d2b4522c859e17f83b0ea0316f70c2f4643649c3caa5fdc52e'
ARCHIVE_ROOT = Path(__file__).resolve().parent
ARCHIVE = ARCHIVE_ROOT/'evidence'/'independent'/(ARCHIVE_PIN[:16]+'.report.json')


def bundle(path,expected=None):
    require(path.name.endswith('.report.json'),'Supply a .report.json file')
    archived = path.resolve() == ARCHIVE
    if archived and expected is None:
        expected = ARCHIVE_PIN
    r=contest.file_json(path)
    for stage,wanted in stages(r).items():
        source=path.with_name(path.name.removesuffix('.report.json')+'.'+stage+'.json')
        if archived:
            source = ARCHIVE_ROOT/'commitments'/(ARCHIVE_PIN+'.'+stage+'.json')
        require(digest(contest.file_json(source))==digest(wanted),stage+' differs from report')
    require(contest.verify(r,expected),'Incomplete round')
    return r

def publish(root,base,stage,data):
    # Only signed, pre-reveal records go into the externally hosted directory.
    require(stage in ('manifest','sealed'),'Unexpected publication stage')
    require(set(data)==set(['commit','manifest','precommit']+(['seals','barrier'] if stage=='sealed' else [])),'Unexpected publication fields')
    url=urlparse(base)
    require(url.scheme=='https' and url.hostname and not (url.username or url.password or url.query or url.fragment),'Use a public HTTPS directory')
    name=data['commit']+'.'+stage+'.json'
    path=root/name
    store(path,data)
    expected=path.read_bytes()
    with urlopen(base.rstrip('/')+'/'+name,timeout=5) as response:
        require(response.geturl().startswith('https://') and response.read(len(expected)+1)==expected,'Public readback differs')
    return dict(file=name,readback=True,digest=digest(data))

def plan(report,state,g):
    require(contest.verify(report),'Missing reply')
    n=report['manifest']['network']
    require(n and state['network']=='test' and state['netuid']==760,'Registered testnet reports only')
    require(state['block']==g['block'] and n['target']<=g['block']<=n['target']+g['tempo'],'Report outside one-tempo window')
    require(contest.check_roster(g,n)==n['uids'],'Roster changed')
    contest.check_owners(n,g)
    require(state['commit_reveal'] and not state['pending'],'Commit-reveal disabled or pending commit')
    require(g['block']-state['last_update']>=state['rate_limit'],'Validator rate limit')
    scores=report['results']
    require(not scores.get('attribution',{}).get('review'),'Shared predictions across owners require review')
    require(scores['unallocated']==0,'Partial allocation cannot be normalized')
    vector=sorted((n['uids'][contest.role(k)],v['share']) for k,v in scores['board'].items() if v['share']>0)
    require(len(vector)>=max(1,g['min_allowed_weights']) and math.isclose(sum(w for i,w in vector),1,abs_tol=1e-10),'Insufficient weight mass')
    require(all(w<=g['max_weights_limit']/65535+1e-12 for _,w in vector),'Clipping would change allocation')
    return dict(commit=report['commit'],network='test',netuid=760,block=g['block'],
                uids=[i for i,w in vector],weights=[w for i,w in vector],version=int(g['weights_version']))

def preview(p):
    require(p['network']=='test' and p['netuid']==760,'Testnet 760 only')
    ids, weights = p['uids'],p['weights']
    require(len(ids)==len(weights)>0 and all(type(i) is int and i>=0 for i in ids)
            and len(set(ids))==len(ids),'Invalid or repeated UID')
    require(all(type(w) in (float,int) and 0<w<=1 for w in weights)
            and math.isclose(sum(weights),1,rel_tol=0,abs_tol=1e-9),'Invalid weight budget')
    cmd=['btcli','tx','set-weights','--network','test','--netuid','760','-w','axiom','-H','validator',
         '--uids',','.join(map(str,p['uids'])),'--weights',','.join(map(str,p['weights'])),
         '--version-key',str(p['version']),'--dry-run']
    result=subprocess.run(cmd,check=True,timeout=100,text=True,capture_output=True)
    return dict(argv=cmd,output=result.stdout)

def cpu():
    usage=[resource.getrusage(who) for who in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    return sum(u.ru_utime+u.ru_stime for u in usage)

def cycle(root,peers,local=False,dry_run=False,publish_dir=None,public_url=None,minimum=0,github=None):
    require(not github or (not local and not publish_dir and not public_url),'Choose one registered publisher')
    start,work=time.monotonic(),cpu()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder=root/stamp
    folder.mkdir(parents=True,exist_ok=False)
    log=dict(utc=stamp,mode='local' if local else 'registered',publication=[],fee_rao=0,submitted=False)
    def record(stage,data):
        path=folder/(data['commit'][:16]+'.'+stage+'.json')
        store(path,data)
        print(stage,path,data['commit'],flush=True)
        if publish_dir and stage!='report':
            log['publication'].append(publish(publish_dir,public_url,stage,data))
        if github and stage!='report':
            import publish760
            log['publication'].append(publish760.send(github,stage,data))
        return path
    try:
        if local:
            require(not peers and not dry_run,'Local mode has no peer or weight flags')
            with contest.services() as ports:r=contest.run(ports,announce=record)
        else:
            r=contest.registered(peers,record,minimum)
        path=record('report',r)
        log.update(commit=r['commit'],report=path.name,board=r['results']['board'])
        if 'attribution' in r['results']:
            log['attribution']=r['results']['attribution']
        if contest.current(r['manifest']):
            log.update(absent_uids=r['results']['absent_uids'],missing_replies=r['results']['missing_replies'])
        bundle(path,r['commit'])
        if not local:
            owners=contest.verify_chain(r,minimum)
            log["external_coldkeys"]=owners
            print("Distinct peer coldkeys outside owner",owners)
            log['historical_check']=True
            state,g=monitor760.observe()
            store(folder/'snapshot.json',state)
            try:
                p=plan(r,state,g)
            except ValueError as exc:
                log['blocked']=str(exc)
                if dry_run:raise
            else:
                store(folder/'plan.json',p)
                log['plan']=p
                if dry_run:log['preview']=preview(p)
        log['status']='blocked' if 'blocked' in log else 'complete'
    except Exception as exc:
        log.update(status='failed',error=str(exc))
        raise
    finally:
        log.update(wall_seconds=round(time.monotonic()-start,3),cpu_seconds=round(cpu()-work,3))
        store(folder/'cycle.json',log)
        print(json.dumps(log,indent=2),flush=True)
    return log

def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--local',action='store_true')
    mode.add_argument('--registered',action='store_true')
    mode.add_argument('--verify',type=Path)
    mode.add_argument('--verify-chain',type=Path)
    parser.add_argument('--expect')
    parser.add_argument('--peer-port',action='append',default=[],type=int)
    parser.add_argument('--cycles',type=int,default=1)
    parser.add_argument('--interval',type=int,default=120)
    parser.add_argument('--preview',action='store_true')
    parser.add_argument('--publish-dir',type=Path)
    parser.add_argument('--public-url')
    parser.add_argument('--min-independent',type=int,default=0,help='Require distinct non-owner peer coldkeys')
    parser.add_argument('--publish-github',metavar='OWNER/REPO',help='Publicly commit manifest and seals using gh')
    args=parser.parse_args()
    require(not args.publish_github or args.registered,'GitHub publishing requires --registered')
    require(0<=args.min_independent<=9 and (not args.min_independent or args.registered or args.verify_chain),'Peer threshold requires registered mode or historical verification')
    if args.verify or args.verify_chain:
        r=bundle(args.verify or args.verify_chain,args.expect)
        if args.verify_chain:
            print('Distinct peer coldkeys outside owner',contest.verify_chain(r,args.min_independent))
            print('Historical roster and finalized hashes matched')
        if not args.verify_chain:print('Offline consistency only. Pin --expect independently and use --verify-chain for identity.')
        print('Three stages verified',r['commit'],json.dumps(r['results']['board'],indent=2))
        return
    require(1<=args.cycles<=100 and args.interval>=1,'Use 1–100 cycles and a positive interval')
    require(bool(args.publish_dir)==bool(args.public_url),'Supply both publication options')
    for i in range(args.cycles):
        if i:time.sleep(args.interval)
        cycle(contest.ROOT/'cycles',args.peer_port,args.local,args.preview,args.publish_dir,args.public_url,args.min_independent,args.publish_github)

if __name__=='__main__':main()
