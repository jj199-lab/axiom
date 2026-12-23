from proof import Endpoint,verify
from dimensions import SPECS,dimension
import json,random,sys,time,subprocess,secrets,http.client
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from mathcore import calculate,F
ROOT=Path(__file__).resolve().parent
POLICIES=['search','basic','constant']
import hashlib
from generator import make_tasks
from legacy import sample as engineering_sample,answer as engineering_answer

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

from science import make_noisy,relative,allocate
from generator import fingerprint
from dimensions import Z
from itertools import permutations

def public(tasks):
    return [{k:t[k] for k in ('dimensions','examples','tolerance')} for t in tasks]

def cases(task,r,n,wide=False,boundary=False):
    out=[]
    while len(out)<n:
        i=task['engine']
        if i is None:
            lo,hi=((21,50) if wide else (2,20)) if task.get('noisy') else ((1001,5000) if wide else (2,1000))
            x={k:r.randint(lo,hi) for k in 'abc'}
        else:
            x=engineering_sample(i,r,boundary and not out)
            if wide:x['a']=r.randint(1501,5000)
        try:
            y=calculate(task['formula'],x) if i is None else engineering_answer(i,x)
        except ZeroDivisionError:continue
        if task.get('noisy'):y*=F(10000+r.randint(-50,50),10000)
        values={task['perm'][k]:v for k,v in x.items()}
        out.append(dict(x={k:values[k] for k in 'abc'},y=str(y)))
    return out

def generate(seed,nonce,height,*,reveal):
    r=random.Random(f'examples8:{seed}')
    h=random.Random(f'hidden8:{seed}:{nonce}:{height}')
    base=make_tasks(seed)
    tasks=base[:2]+base[4:7]+list(make_noisy(r))
    r.shuffle(tasks)
    result=[]
    used=set()
    for t in tasks:
        # Anonymize variable order, preserving the mapping on the revealed task.
        for perm in r.sample(list(permutations('abc')),6):
            rename=dict(zip('abc',perm))
            expr=[rename.get(k,k) for k in t['formula']]
            key=fingerprint(expr)
            if key not in used:break
        else:raise ValueError('No unused variable permutation')
        used.add(key)
        t['perm']=rename
        order=[perm.index(k) for k in 'abc']
        labels=t['labels'].split(' · ')
        noisy=t.get('noisy',False)
        item=dict(name=t['name'],labels=' · '.join(labels[i] for i in order),units=t['units'],
                  dimensions=[t['spec'][i] for i in order]+[t['spec'][-1]],
                  examples=cases(t,r,12),kind='demo' if t['engine'] is not None else 'noisy' if noisy else 'generated',
                  tolerance='1/50' if noisy else '0')
        if reveal:
            item.update(formula=expr,audit=cases(t,h,24,boundary=True)+cases(t,h,8,wide=True))
        result.append(item)
    return result if reveal else public(result)

def grade(t,expr):
    verdict=dimension(expr,t['dimensions'])
    tol=F(t['tolerance'])
    hits=[]
    errors=[]
    predictions=[]
    for e in t['examples']+t['audit']:
        try:
            v=calculate(expr,e['x'])
            error=relative(v,F(e['y']))
            predictions.append(str(v))
        except (ValueError,ZeroDivisionError):
            error=F(1)
            predictions.append(None)
        hits.append(error<=tol)
        errors.append(min(F(1),error))
    pts=sum(hits[12:])
    credit=0
    if verdict=='Pass' and t['kind']!='demo':
        if tol:
            # Smooth error score plus a 0.5% cost per token beyond 15.
            loss=sum(errors[12:])/32
            credit=round(float(32*max(0,1-loss/(5*tol))*(1-F(max(0,len(expr)-15),200))),8)
            mean=sum(F(e['y']) for e in t['examples'])/12
            baseline=sum(min(F(1),relative(mean,F(e['y']))) for e in t['audit'])/32
            if loss>=baseline or len(set(predictions[12:])-{None})<2:credit=0
        elif all(hits[:12]):credit=pts
    return dict(tokens=expr,visible=sum(hits[:12]),hits=pts,regular=sum(hits[12:36]),wide=sum(hits[36:]),
                dimension=verdict,credit=credit,predictions=predictions[12:])

def score(tasks,miners):
    for m in miners:
        m['checks']=[grade(t,e) for t,e in zip(tasks,m.pop('entries'),strict=True)]
        m['points']=round(sum(c['credit'] for c in m['checks']),8)
        m['behavior']=digest([c['predictions'] if c['credit'] else None for t,c in zip(tasks,m['checks']) if t['kind']!='demo'])
    return allocate(miners)

@contextmanager
def services():
    procs={}
    try:
        ports={}
        for name in POLICIES:
            p=subprocess.Popen([sys.executable,str(ROOT/'miner.py'),name],stdout=subprocess.PIPE,text=True)
            procs[name]=p
            port,key=p.stdout.readline().split()
            ports[name]=Endpoint(port,key)
        yield ports
    finally:
        for p in procs.values():
            p.terminate()
            try: p.wait(timeout=2)
            except subprocess.TimeoutExpired: p.kill();p.wait()
            p.stdout.close()
from wire import request,check_seal,opening
import asyncio

async def collect(ports,tasks,commit,on_sealed=None):
    start=time.monotonic()
    async def seal_one(name,port):
        challenge=commit+':'+name
        result=await request(port,'commit',dict(challenge=challenge,tasks=tasks))
        try:
            check_seal(port.key,challenge,tasks,result)
            return result
        except (TypeError,ValueError,AttributeError,KeyError):return None
    seals=await asyncio.gather(*(seal_one(n,p) for n,p in ports.items()))
    if on_sealed is not None:on_sealed(dict(zip(ports,seals)))
    # Barrier: do not request any answers until every commit has arrived or timed out.
    async def reveal(item,seal):
        name,port=item
        challenge=commit+':'+name
        receipt=None
        if seal:
            reply=await request(port,'reveal',dict(challenge=challenge))
            try:receipt=opening(port.key,challenge,tasks,seal,reply)
            except (ValueError,TypeError,KeyError):pass
        return dict(name=name,receipt=receipt,status='online' if receipt else 'unavailable',
                    ms=round((time.monotonic()-start)*1000,1),
                    entries=receipt['answers'] if receipt else [[] for _ in tasks])
    return await asyncio.gather(*(reveal(i,s) for i,s in zip(ports.items(),seals)))

def run(ports,seed=None,block=None,nonce=None,history=(),trial=False,anchor=None):
    seed=secrets.token_hex(16) if seed is None else seed
    nonce=secrets.randbits(128) if nonce is None else nonce
    tasks=generate(seed,nonce,None,reveal=False)
    keys={name:getattr(port,'key',None) for name,port in ports.items()}
    commit=digest(['AXIOM-9',trial,seed,nonce,keys,tasks,anchor])
    miners=asyncio.run(collect(ports,tasks,commit))
    height=block() if callable(block) else block
    full=generate(seed,nonce,height,reveal=True)
    for m in miners:m['key']=keys[m['name']]
    return dict(version=9,seed=seed,nonce=nonce,height=height,commit=commit,
                tasks=full,miners=score(full,miners))
if __name__=='__main__':
    with services() as ports:print(json.dumps(run(ports,42,nonce=17),indent=2))
