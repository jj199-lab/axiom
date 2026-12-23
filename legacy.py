from proof import Endpoint,verify
from dimensions import SPECS,dimension
import json,random,sys,time,subprocess,secrets,http.client
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from mathcore import calculate,F
ROOT=Path(__file__).resolve().parent
POLICIES=['search','basic','constant']
# name, input labels, output units, independent target
TASKS=[
 ('Evaporation','Feed kg/h · Solids % · Target %','kg/h concentrate',lambda a,b,c:a*b/c),
 ('Dilution','Feed kg/h · Solids % · Water kg/h','% solids',lambda a,b,c:b/(1+c/a)),
 ('Sensible heating','Flow kg/h · Heat capacity kJ/kg/K · Rise K','kW',lambda a,b,c:a/3600*b*c),
 ('Tank inventory','Flow m³/h · Density kg/m³ · Time h','kg',lambda a,b,c:c*a*b),
 ('Solute mixing','Feed kg/h · Solids % · Added solute kg/h','kg/h solute',lambda a,b,c:a*(b/100)+c),
 ('Water removal','Initial mass kg · Final mass kg · Batches','kg removed',lambda a,b,c:c*(a-b))]
TASKS.extend([
 ('Pressure rise','Initial Pa · Force N · Area m²','Pa',lambda a,b,c:a+b/c),
 ('Inventory growth','Initial kg · Inflow kg/h · Time h','kg',lambda a,b,c:a+b*c),
 ('Combined inflow','Flow A kg/h · Flow B kg/h · Time h','kg',lambda a,b,c:(a+b)*c),
 ('Filling time','Volume m³ · Flow A m³/h · Flow B m³/h','h',lambda a,b,c:a/(b+c)),
 ('Recovery','Feed kg · Product kg · Loss kg','% remaining',lambda a,b,c:100*(a-b-c)/a)])
def sample(i,r,edge=False):
    a=r.randint(150,1500)
    b=r.randint(1,24) if i!=3 else r.randint(650,1300)
    c=r.randint(30,80) if i!=5 else r.randint(1,10)
    if edge:
        if i==3: c=0
        elif i==5: b=a
        else: b=0
    return dict(a=a,b=b,c=c)
def answer(i,x):
    return TASKS[i][3](*(F(x[k]) for k in 'abc'))
def samples(i,r,n):
    return [dict(x=x,y=str(answer(i,x))) for x in (sample(i,r) for _ in range(n))]
def grade(i,expr,examples,hidden):
    def ok(d):
        try: return calculate(expr,d)==answer(i,d)
        except (ValueError,ZeroDivisionError): return False
    visible=sum(ok(e['x']) for e in examples)
    hits=sum(map(ok,hidden))
    return dict(tokens=expr,visible=visible,hits=hits,credit=hits if visible==len(examples) else 0)
@contextmanager
def services():
    procs={}
    try:
        ports={}
        for name in POLICIES:
            p=subprocess.Popen([sys.executable,str(ROOT/'legacy_miner.py'),name],stdout=subprocess.PIPE,text=True)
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
    (name,port),tasks=item
    start=time.perf_counter()
    conn=http.client.HTTPConnection('127.0.0.1',int(port),timeout=3)
    receipt=None
    challenge=secrets.token_hex(32)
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
def run(ports,seed=None,block=None,nonce=None,history=()):
    seed=secrets.randbits(32) if seed is None else seed
    r=random.Random(seed)
    ids=list(range(6))+r.sample(range(6,len(TASKS)),2)
    tasks=[]
    for i in ids:
        n,l,u,_=TASKS[i]
        tasks.append(dict(name=n,labels=l,units=u,examples=samples(i,r,4),dimensions=SPECS[i]))
    with ThreadPoolExecutor(4) as pool:
        miners=list(pool.map(ask,[(p,tasks) for p in ports.items()]))
    height=block() if callable(block) else block
    nonce=secrets.randbits(48) if nonce is None else nonce
    hidden=random.Random(f'{seed}:{height}:{nonce}')
    for m in miners: m['checks']=[]
    for k,t in enumerate(tasks):
        i=ids[k]
        xs=[sample(i,hidden) for _ in range(31)]+[sample(i,hidden,True)]
        t['audit']=[dict(x=x,y=str(answer(i,x))) for x in xs]
        for m in miners:
            expr=m['entries'][k]
            verdict=dimension(expr,SPECS[i])
            if verdict in ('Invalid token','Invalid expression','Too long','No expression'): expr=[]
            chk=grade(i,expr,t['examples'],xs)
            chk['dimension']=verdict
            if verdict!='Pass': chk['credit']=0
            m['checks'].append(chk)
    for m in miners:
        del m['entries']
        m['points']=sum(c['credit'] for c in m['checks'])
        m['score']=m['points']/256
        past=[h['scores'][m['name']] for h in history[-9:] if m['name'] in h['scores']]
        m['consistency']=sum(past+[m['score']])/(len(past)+1)
        m['merit']=m['score']**2*(0.5+0.5*m['consistency'])
    total=sum(m['merit'] for m in miners)
    for m in miners: m['weight']=m['merit']/total if total else 0
    return dict(prior=list(history[-9:]),seed=seed,nonce=nonce,height=height,tasks=tasks,miners=miners)
if __name__=='__main__':
    with services() as ports: print(json.dumps(run(ports,42,nonce=17),indent=2))
