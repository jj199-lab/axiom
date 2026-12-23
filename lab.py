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

def public(tasks):
    return [{k:v for k,v in t.items() if k not in ('audit','formula')} for t in tasks]

def cases(task,r,n,wide=False,boundary=False):
    out=[]
    i=task['engine']
    while len(out)<n:
        if i is None:
            low,high=(1001,5000) if wide else (2,1000)
            x={k:r.randint(low,high) for k in 'abc'}
        else:
            x=engineering_sample(i,r,boundary and not out)
            if wide:x['a']=r.randint(1501,5000)
        try:
            y=calculate(task['formula'],x) if i is None else engineering_answer(i,x)
        except ZeroDivisionError:continue
        out.append(dict(x=x,y=str(y)))
    return out

def generate(seed,nonce,height,*,reveal):
    r=random.Random(f'examples:{seed}')
    h=random.Random(f'hidden:{seed}:{nonce}:{height}')
    result=[]
    for t in make_tasks(seed):
        item=dict(name=t['name'],labels=t['labels'],units=t['units'],dimensions=t['spec'],
                  examples=cases(t,r,4),kind='generated' if t['engine'] is None else 'engineering')
        if reveal:
            item.update(formula=t['formula'],audit=cases(t,h,24,boundary=True)+cases(t,h,8,wide=True))
        result.append(item)
    return result

def grade(t,expr):
    def hit(case):
        try:return calculate(expr,case['x'])==F(case['y'])
        except (ValueError,ZeroDivisionError):return False
    verdict=dimension(expr,t['dimensions'])
    visible=sum(map(hit,t['examples']))
    regular=sum(map(hit,t['audit'][:24]))
    wide=sum(map(hit,t['audit'][24:]))
    hits=regular+wide
    return dict(tokens=expr,visible=visible,hits=hits,regular=regular,wide=wide,dimension=verdict,
                credit=hits if visible==4 and verdict=='Pass' else 0)

def score(tasks,miners):
    for m in miners:
        answers=m.pop('entries')
        m['checks']=[grade(t,e) for t,e in zip(tasks,answers,strict=True)]
        m['points']=sum(c['credit'] for c in m['checks'])
        m['score']=m['points']/256
        m['merit']=m['score']**2
    total=sum(m['merit'] for m in miners)
    for m in miners:m['weight']=m['merit']/total if total else 0
    return miners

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
def ask(item):
    (name,port),tasks,commit=item
    start=time.perf_counter()
    conn=http.client.HTTPConnection('127.0.0.1',int(port),timeout=3)
    receipt=None
    challenge=commit+':'+name
    try:
        conn.request('POST','/solve',json.dumps(tasks),{'Content-Type':'application/json','X-Challenge':challenge})
        res=conn.getresponse()
        raw=res.read(16385)
        if res.status!=200 or len(raw)>16384: raise ValueError()
        entries=json.loads(raw)
        if name in POLICIES:
            if not isinstance(port,Endpoint) or type(entries)!=list or len(entries)!=2: raise ValueError()
            entries,sig=entries
            verify(port.key,challenge,tasks,entries,sig)
            receipt=dict(key=port.key,challenge=challenge,signature=sig,answers=entries)
        if type(entries)!=list or len(entries)!=len(tasks): raise ValueError()
        status='online'
    except (ValueError,OSError,http.client.HTTPException) as exc:
        entries=[[] for _ in tasks]; status='unavailable'
    finally: conn.close()
    return dict(receipt=receipt if status=="online" else None,name=name,status=status,ms=round((time.perf_counter()-start)*1000,1),entries=entries)
def run(ports,seed=None,block=None,nonce=None,history=(),trial=False):
    seed=secrets.token_hex(16) if seed is None else seed
    nonce=secrets.randbits(128) if nonce is None else nonce
    tasks=generate(seed,nonce,None,reveal=False)
    keys={name:getattr(port,'key',None) for name,port in ports.items()}
    commit=digest(['AXIOM-7',trial,seed,nonce,keys,tasks])
    with ThreadPoolExecutor(4) as pool:
        miners=list(pool.map(ask,[(p,tasks,commit) for p in ports.items()]))
    height=block() if callable(block) else block
    full=generate(seed,nonce,height,reveal=True)
    return dict(version=7,seed=seed,nonce=nonce,height=height,commit=commit,
                tasks=full,miners=score(full,miners))
if __name__=='__main__':
    with services() as ports:print(json.dumps(run(ports,42,nonce=17),indent=2))
