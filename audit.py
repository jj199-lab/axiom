"""Rebuild cases and independently tally signed answers without rerunning miners."""
import json,math
from lab import public,generate,digest,POLICIES,calculate,dimension,F
from proof import verify

def require(cond,reason):
    if not cond:raise ValueError(reason)

def tally(task,expr):
    hits=[]
    for e in task['examples']+task['audit']:
        try: hits.append(calculate(expr,e['x'])==F(e['y']))
        except (ValueError,ZeroDivisionError): hits.append(False)
    verdict=dimension(expr,task['dimensions'])
    total=sum(hits[4:])
    return dict(tokens=expr,dimension=verdict,visible=sum(hits[:4]),hits=total,
                regular=sum(hits[4:28]),wide=sum(hits[28:]),
                credit=total if all(hits[:4]) and verdict=='Pass' else 0)

def audit(r):
    expected={'version','tasks','miners','seed','nonce','height','commit'}
    if 'network' in r:expected.update(('network','validator_signature'))
    require(set(r)==expected and r['version']==7,'Unexpected round schema')
    seed,nonce,height=r['seed'],r['nonce'],r['height']
    require(type(seed) in (str,int) and len(str(seed))<=64 and type(nonce)==int and 0<=nonce<2**128,'Bad seed or nonce')
    require(height is None or type(height)==int and height>0,'Bad height')
    tasks=generate(seed,nonce,height,reveal=True)
    require(digest(tasks)==digest(r['tasks']),'Tasks or hidden cases changed')
    miners=r['miners']
    require([m['name'] for m in miners]==POLICIES,'Expected three named miners in order')
    keys={m['name']:m['receipt']['key'] for m in miners}
    require(len(set(keys.values()))==3,'Repeated identity')
    commit=digest(['AXIOM-7','network' in r,seed,nonce,keys,public(tasks)])
    require(commit==r['commit'],'Commitment mismatch')
    merits=[]
    for m in miners:
        p=m['receipt']
        require(set(p)=={'key','challenge','signature','answers'},'Bad receipt')
        require(p['challenge']==commit+':'+m['name'],'Wrong challenge')
        require(type(p['answers'])==list and len(p['answers'])==8,'Wrong answer count')
        verify(tasks=public(tasks),**p)
        checks=[tally(t,e) for t,e in zip(tasks,p['answers'])]
        require(digest(checks)==digest(m['checks']),'Grading mismatch')
        points=sum(c['credit'] for c in checks)
        merit=(points/256)**2
        require(digest([points,points/256,merit])==digest([m['points'],m['score'],m['merit']]),'Score mismatch')
        require(m['status']=='online' and type(m['ms']) in (int,float) and math.isfinite(m['ms']) and m['ms']>=0,'Incomplete response')
        require(set(m)=={'name','receipt','status','ms','score','merit','weight','points','checks'},'Unexpected miner fields')
        merits.append(merit)
    total=sum(merits)
    require(digest([m['weight'] for m in miners])==digest([v/total if total else 0 for v in merits]),'Weight mismatch')

def unique(pairs):
    require(len(pairs)==len(dict(pairs)),'Duplicate JSON field')
    return dict(pairs)
