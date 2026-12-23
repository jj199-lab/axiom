"""Signed, read-only measurements trial. Never constructs a weights transaction."""
import argparse, asyncio, hashlib, json, math, re, secrets
from pathlib import Path
from statistics import fmean
import experiment as pipe
from lab import collect, services, ROOT
from mathcore import calculate
from science import regress, rational, F
from wire import digest, unique, check_seal, opening

YACHT='00dfecc0fc01ddd4c90b558a3ac11b246df8ebcfea130724223475a9a67f0ea1'
SOURCES=[dict(doi=pipe.SOURCE,sha256=pipe.SHA),dict(doi='https://doi.org/10.24432/C5XG7R',sha256=YACHT)]
VERSION='AXIOM-field-1'

def require(ok,reason):
    if not ok: raise ValueError(reason)

def datasets(path=ROOT/'yacht_hydrodynamics.data'):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==YACHT,'Yacht data changed')
    groups={}
    for line in raw.decode('ascii').splitlines():
        if not line.strip(): continue
        *hull,x,y=map(float,line.split())
        groups.setdefault(tuple(hull),[]).append([x,y])
    require(len(groups)==22,'Unexpected hull count')
    tasks=[dict(id='pipeline',geometry=[],train=4,rows=[[r['Re'],r['K']] for r in pipe.measurements()])]
    for i,(hull,rows) in enumerate(groups.items(),1):
        rows.sort()
        require([x for x,y in rows]==[i/1000 for i in range(125,451,25)],'Wrong speed grid')
        tasks.append(dict(id=f'hull-{i:02}',geometry=list(hull),train=10,rows=rows))
    return tasks

def public():
    return [dict(id=t['id'],geometry=t['geometry'],samples=t['rows'][:t['train']]) for t in datasets()]

def answers(tasks,policy):
    require(digest(tasks)==digest(public()),'Training set mismatch')
    result=[]
    for t in tasks:
        rows=t['samples']
        if policy=='constant':
            expr=rational(F(str(rows[0][1])))
        elif t['id']=='pipeline':
            if policy=='search':
                expr=['a' if v=='Re' else v for v in pipe.reference([dict(Re=x,K=y) for x,y in rows])]
            else:
                # Fit the same raw linear baseline in scaled coordinates.
                bias,slope=pipe.fit([dict(Re=x/100000,K=y) for x,y in rows],False)
                expr=rational(F(str(bias)))+['a','100000','/']+rational(F(str(slope)))+['*','-' if slope<0 else '+']
        else:
            examples=[dict(x=dict(a=str(x),b=1,c=1),y=str(y)) for x,y in rows]
            expr=regress(dict(examples=examples),policy=='search')
            expr=['1' if v in ('b','c') else v for v in expr]
        result.append(expr)
    return result

def evaluate(t,expressions):
    train=t['train']
    x,y=zip(*t['rows'])
    fits=[dict(Re=a,K=b) for a,b in t['rows'][:train]]
    def metrics(pred):
        errors=[abs(p/v-1) for p,v in zip(pred[train:],y[train:],strict=True)]
        return dict(predictions=pred,errors=errors,mape=fmean(errors))
    models={}
    for power,name in enumerate(['Linear','Power law']):
        a,b=pipe.fit(fits,power)
        models[name]=dict(coefficients=[a,b],**metrics([a*v**b if power else a+b*v for v in x]))
    thresholds=[v['mape'] for v in models.values()]
    for name,expr in expressions.items():
        try:
            pred=[float(calculate(expr,{'a':str(v)})) for v in x]
            require(all(math.isfinite(p) for p in pred),'Invalid output')
            result=metrics(pred)
            result.update(pipe.score(result['errors'],thresholds,len(expr)))
            if min(pred)<=0:result.update(invalid=True,reason='Nonpositive prediction',qualified=False,credit=0)
        except (ArithmeticError,ValueError,TypeError):
            result=dict(qualified=False,credit=0,invalid=True,reason='Missing or invalid expression')
        models[name]=dict(tokens=expr,**result)
    winners=[k for k,v in models.items() if v.get('qualified')]
    best=max((models[k]['credit'] for k in winners),default=0)
    return dict(**t,models=models,winners=[k for k in winners if models[k]['credit']==best])

def results(receipts):
    cases=[evaluate(t,{k:p['answers'][i] if p else [] for k,p in receipts.items()})
           for i,t in enumerate(datasets())]
    summary={}
    for name in cases[0]['models']:
        rows=[t['models'][name] for t in cases[1:]]
        summary[name]=dict(invalid=sum(v.get('invalid',False) for v in rows),qualified=sum(v.get('qualified',False) for v in rows),
            mean_credit=fmean(v.get('credit',0) for v in rows),
            mape=fmean(v['mape'] for v in rows) if all('mape' in v for v in rows) else None)
    return dict(cases=cases,yachts=summary)

def challenge(nonce,keys,network):
    return digest([VERSION,SOURCES,nonce,keys,network,public()])

def run(ports,network=None):
    keys={k:p.key for k,p in ports.items()}
    nonce=secrets.token_hex(24)
    commit=challenge(nonce,keys,network)
    replies=asyncio.run(collect(ports,public(),commit))
    receipts={m['name']:m['receipt'] for m in replies}
    return dict(version=VERSION,sources=SOURCES,nonce=nonce,keys=keys,network=network,
                receipts=receipts,commit=commit,results=results(receipts))

def verify(r):
    n=r['network']
    fields={'version','sources','nonce','keys','network','receipts','commit','results'}
    require(set(r)==fields|({'signature'} if n is not None else set()),'Unexpected fields')
    require(r['version']==VERSION and r['sources']==SOURCES,'Wrong version')
    keys=r['keys']
    require({'search','basic','constant'}<=set(keys)==set(r['receipts']) and len(keys)<=12,'Roster mismatch')
    require(all(k in ('search','basic','constant') or re.fullmatch('peer_[0-9]+',k) for k in keys),'Bad role')
    require(len(set(keys.values()))==len(keys) and all(re.fullmatch('[0-9a-f]{64}',k) for k in keys.values()),'Bad keys')
    require(re.fullmatch('[0-9a-f]{48}',r['nonce']),'Bad nonce')
    c=challenge(r['nonce'],keys,n)
    require(c==r['commit'],'Wrong challenge')
    tasks=public()
    for k,p in r['receipts'].items():
        if p is None: continue
        ch=c+':'+k
        check_seal(keys[k],ch,tasks,p['seal'])
        q=opening(keys[k],ch,tasks,p['seal'],[p['answers'],p['salt'],p['signature']])
        require(p==q,'Wrong receipt')
    require(digest(results(r['receipts']))==digest(r['results']),'Results differ')
    if n is not None:
        import subnet760 as s
        roles={'formula' if k=='search' else k:k for k in keys}
        ids=n['uids']
        require(n['netuid']==760 and type(n['block'])==int and n['block']>=8718812 and re.fullmatch('0x[a-f0-9]{64}',n['hash']),'Wrong anchor')
        require(set(ids)==set(n['addresses'])==set(roles)|{'validator'} and set(n['sessions'])==set(roles),'Bad roles')
        require(len(ids)==len(set(ids.values()))==len(set(n['addresses'].values())) and all(type(i)==int and 0<=i<256 for i in ids.values()),'Bad UID')
        for role,k in roles.items():
            if role.startswith('peer_'):require(role=='peer_'+str(ids[role]),'Peer mismatch')
            s.check('session',[760,keys[k]],n['sessions'][role],n['addresses'][role])
        s.check(VERSION,{k:v for k,v in r.items() if k!='signature'},r['signature'],n['addresses']['validator'])

def chain_check(r):
    import subnet760 as s
    verify(r)
    n=r['network']
    require(n is not None,'Local trial')
    g,h=asyncio.run(s.snapshot(n['block']))
    require(h==n['hash'] and s.roster(g,n['addresses'])==n['uids'],'Testnet roster mismatch')

def registered(peers):
    import subnet760 as s
    require(len(peers)<=9 and all(1024<=v<=65535 for v in peers),'Invalid peer ports')
    addresses={k:s.Wallet(name='axiom',hotkey=k).hotkey.ss58_address for k in s.ROLES}
    g,h=asyncio.run(s.snapshot())
    with s.workers(addresses,peers,g) as (ports,proofs):
        n=dict(netuid=760,block=g['block'],hash=h,addresses=addresses,sessions=proofs,uids=s.roster(g,addresses))
        r=run(ports,n)
    r['signature']=s.sign_message_key(s.message(VERSION,r),s.Wallet(name='axiom',hotkey='validator').hotkey)
    return r

def read(path):
    r=json.loads(path.read_text(),object_pairs_hook=unique)
    verify(r)
    return r

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--registered',action='store_true')
    modes.add_argument('--verify',type=Path)
    modes.add_argument('--verify-chain',type=Path)
    parser.add_argument('--peer-port',type=int,action='append',default=[])
    args=parser.parse_args()
    if args.verify or args.verify_chain:
        r=read(args.verify or args.verify_chain)
        print('Offline report reproduced against embedded keys')
        if args.verify_chain:
            chain_check(r)
            print('Historical testnet roster and block hash confirmed')
    else:
        if args.registered:r=registered(args.peer_port)
        else:
            with services() as ports:r=run(ports)
        verify(r)
        path=ROOT/('field-'+r['commit'][:16]+'.json')
        path.write_text(json.dumps(r,indent=2))
        print('Saved',path)
        if args.registered:
            chain_check(r)
            print('Historical testnet roster and block hash confirmed')
    print('Signed replies',sum(bool(p) for p in r['receipts'].values()),'of',len(r['keys']))
    print('Pipeline winners',r['results']['cases'][0]['winners'])
    print(json.dumps(r['results']['yachts'],indent=2))
