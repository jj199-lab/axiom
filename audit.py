"""Reconstruct v8 tasks and score signed replies. Chain evidence checked separately."""
from lab import public,generate,digest,POLICIES,calculate,dimension,F
from wire import unique,check_seal,opening
import math,re

def require(cond,reason):
    if not cond:raise ValueError(reason)

def tally(task,expr):
    verdict=dimension(expr,task['dimensions'])
    predicted=[]
    errors=[]
    for e in task['examples']+task['audit']:
        try:
            y=calculate(expr,e['x'])
            truth=F(e['y'])
            errors.append(abs(truth-y)/max(1,abs(truth)))
            predicted.append(str(y))
        except (ValueError,ZeroDivisionError):
            errors.append(F(1))
            predicted.append(None)
    tol=F(task['tolerance'])
    passed=[v<=tol for v in errors]
    pts=sum(passed[12:])
    credit=0
    if verdict=='Pass' and task['kind']=='noisy':
        cost=sum(min(F(1),v) for v in errors[12:])
        credit=round(float(max(0,32-10*cost)*F(200-max(0,len(expr)-15),200)),8)
        avg=sum(F(e['y']) for e in task['examples'])/len(task['examples'])
        ref=sum(min(1,abs(avg-F(e['y']))/max(1,abs(F(e['y'])))) for e in task['audit'])
        if cost>=ref or len({v for v in predicted[12:] if v is not None})<2:credit=0
    if verdict=='Pass' and task['kind']=='generated' and all(passed[:12]):credit=pts
    return dict(tokens=expr,dimension=verdict,visible=sum(passed[:12]),hits=pts,
                regular=sum(passed[12:36]),wide=sum(passed[36:]),credit=credit,predictions=predicted[12:])

def audit(r):
    expected={'version','tasks','miners','seed','nonce','height','commit'}
    trial='network' in r
    if trial:expected.update(('network','validator_signature'))
    require(set(r)==expected and r['version']==9,'Unexpected round schema')
    seed,nonce,height=r['seed'],r['nonce'],r['height']
    require(type(seed) in (str,int) and len(str(seed))<=64 and type(nonce)==int and 0<=nonce<2**128,'Bad seed or nonce')
    require(height is None or type(height)==int and height>0 or trial and type(height)==str and re.fullmatch('0x[a-f0-9]{64}',height),'Bad height or block hash')
    tasks=generate(seed,nonce,height,reveal=True)
    require(digest(tasks)==digest(r['tasks']),'Tasks or hidden cases changed')
    miners=r['miners']
    names=[m['name'] for m in miners]
    require(names[:3]==POLICIES and len(set(names))==len(names) and 3<=len(names)<=12,'Expected distinct named miners')
    require(all(re.fullmatch('peer_[0-9]+',v) for v in names[3:]),'Unexpected peer label')
    keys={m['name']:m.get('key') for m in miners}
    require(len(set(keys.values()))==len(miners) and all(type(key)==str and re.fullmatch('[a-f0-9]{64}',key) for key in keys.values()),'Bad session identity')
    commit=digest(['AXIOM-9',trial,seed,nonce,keys,public(tasks),r.get('network',{}).get('anchor')])
    require(commit==r['commit'],'Commitment mismatch')
    groups={}
    for m in miners:
        p=m['receipt']
        if p is None:
            # Silent or invalid miner: recorded, scored zero, does not block the round.
            require(m['status']=='unavailable','Missing receipt')
            answers=[[] for _ in tasks]
        else:
            require(m['status']=='online' and p['key']==m['key'],'Receipt does not match miner')
            require(p['challenge']==commit+':'+m['name'],'Wrong challenge')
            check_seal(p['key'],p['challenge'],public(tasks),p['seal'])
            opened=opening(p['key'],p['challenge'],public(tasks),p['seal'],[p['answers'],p['salt'],p['signature']])
            require(opened==p,'Invalid receipt')
            answers=p['answers']
        checks=[tally(t,e) for t,e in zip(tasks,answers)]
        require(digest(checks)==digest(m['checks']),'Grading mismatch')
        points=round(sum(c['credit'] for c in checks),8)
        require(digest([points,points/192,(points/192)**2])==digest([m['points'],m['score'],m['merit']]),'Score mismatch')
        require(type(m['ms']) in (int,float) and math.isfinite(m['ms']) and m['ms']>=0,'Incomplete response')
        require(set(m)=={'name','receipt','status','ms','score','merit','weight','points','checks','behavior','group_size','key'},'Unexpected miner fields')
        key=digest([c['predictions'] if c['credit'] else None for t,c in zip(tasks,checks) if t['kind']!='demo'])
        require(key==m['behavior'],'Wrong behavior group')
        groups.setdefault(key,[]).append(m)
    total=sum(max(m['merit'] for m in group) for group in groups.values())
    for group in groups.values():
        denom=sum(m['merit'] for m in group)
        cap=max(m['merit'] for m in group)
        for m in group:
            value=cap/total*m['merit']/denom if total and denom else 0
            require(digest([value,len(group)])==digest([m['weight'],m['group_size']]),'Weight mismatch')
