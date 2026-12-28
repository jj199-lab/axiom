"""Dimensionless packed-bed simulator, reference policies and scoring for AXIOM 1.2."""
import math
import random
import re
from statistics import fmean
from fractions import Fraction as F
from mathcore import calculate
from wire import digest

VERSION = 'pressure-1'
RULES = dict(version=VERSION, cases=8, train=12, test=32, noise_bp=50,
             tolerance_bp=500, similarity_bp=50, free_tokens=10, penalty_bp=50)
# a is u/u_ref, y is pressure drop divided by a reference pressure.
def generate(secret, target=None):
    rng = random.Random(digest([VERSION,'training',secret]))
    hold = random.Random(digest([VERSION,'holdout',secret,target])) if target else None
    tasks, truth = [], []
    for _ in range(8):
        alpha, beta = rng.randint(200,2400), rng.randint(200,2400)
        def samples(source, start, count):
            points = []
            for j in range(count):
                x = F(start + j*20 + source.randrange(20), 1000)
                y = x*(alpha+beta*x)/1000
                y *= F(10000 + source.randint(-50,50),10000)
                points.append([str(x),str(y)])
            return points
        tasks.append(dict(kind=VERSION, samples=samples(rng,260,12)))
        if hold:
            truth.append(dict(alpha_milli=alpha,beta_milli=beta,samples=samples(hold,550,32)))
    return tasks, truth

def line(x,y):
    mx,my=fmean(x),fmean(y)
    b=sum((v-mx)*(w-my) for v,w in zip(x,y))/sum((v-mx)**2 for v in x)
    return my-b*mx,b

def xy(points):
    return tuple(zip(*[(float(F(x)),float(F(y))) for x,y in points]))

def solve(t, policy):
    if set(t)!= {'kind','samples'} or t['kind']!=VERSION or len(t['samples'])!=12:
        raise ValueError('Invalid training task')
    for pair in t['samples']:
        if type(pair)!=list or len(pair)!=2 or not all(type(v)==str and re.fullmatch(r"[0-9]{1,16}(/[1-9][0-9]{0,15})?",v) and 0<F(v)<10 for v in pair):
            raise ValueError('Invalid observation')
    if policy=="relative":
        from comparison import relative
        return relative(t["samples"])
    x,y=xy(t['samples'])
    def coeff(v):
        return [str(round(abs(v)*1000000)),'1000000','/']
    if policy=='constant':return coeff(fmean(y))
    if policy=='basic':
        a,b=line(x,y)
        return ['a']+coeff(b)+['*']+coeff(a)+['+' if a>=0 else '-']
    # Fixed physical model. Fit y/x = alpha + beta*x, with no search.
    a,b=line(x,[w/v for v,w in zip(x,y)])
    if min(a,b)<=0:return []
    return coeff(a)+coeff(b)+['a','*','+','a','*']

def allocate(rows, owners=None, *, per_case=True, families=False):
    """Best-first representatives. Absorb near-duplicates without chaining."""
    selected=set()
    groups=[]
    for name in sorted(rows,key=lambda k:(-rows[k]['credit'],k)):
        m=rows[name]
        m.update(group=None,share=0.)
        if not m['credit']:continue
        if per_case and owners is not None:
            owner=owners[name]
            if owner in selected:
                m['allocation']='same coldkey, lower priority'
                continue
            selected.add(owner)
        for group in groups:
            ref=rows[group[0]]['predictions']
            if max(abs(x-y)/max(x,y) for x,y in zip(ref,m['predictions'],strict=True))<=.005:
                group.append(name)
                break
        else:groups.append([name])
    pool=sum(rows[g[0]]['credit']**2 for g in groups)
    for group in groups:
        cap=rows[group[0]]['credit']**2/pool
        if owners is not None:
            # The best entry determines the coldkey budget within this group.
            if families:
                # Compare only to the highest-credit representative, never chain.
                clusters = []
                for name in group:
                    values = rows[name]['predictions']
                    for cluster in clusters:
                        ref = rows[cluster[0]]['predictions']
                        if all(abs(x-y) <= 1e-6*max(x,y)
                               for x,y in zip(values,ref,strict=True)):
                            cluster.append(name)
                            break
                    else:
                        clusters.append([name])
                total = sum(rows[c[0]]['credit']**2 for c in clusters)
                for cluster in clusters:
                    budget = cap*rows[cluster[0]]['credit']**2/total
                    denom = sum(rows[k]['credit']**2 for k in cluster)
                    for k in cluster:
                        rows[k].update(group=group[0], family=cluster[0],
                                       share=budget*rows[k]['credit']**2/denom)
                continue
            buckets={}
            for k in group:
                buckets.setdefault(owners[k],[]).append(k)
            budgets={o:max(rows[k]['credit'] for k in keys)**2 for o,keys in buckets.items()}
            for owner,keys in buckets.items():
                amount=cap*budgets[owner]/sum(budgets.values())
                denom=sum(rows[k]['credit']**2 for k in keys)
                for k in keys:
                    rows[k].update(group=group[0],share=amount*rows[k]['credit']**2/denom)
            continue
        total=sum(rows[k]['credit']**2 for k in group)
        for k in group:
            rows[k].update(group=group[0],share=cap*rows[k]['credit']**2/total)
    return len(groups)

def evaluate(task,truth,entries,owners=None,*,per_case=True, families=False):
    x,y=xy(task['samples'])
    tx,ty=xy(truth['samples'])
    a,b=line(x,y)
    c,d=line(list(map(math.log,x)),list(map(math.log,y)))
    def errors(values):
        return [abs(p/v-1) for p,v in zip(values,ty,strict=True)]
    baselines={'linear':fmean(errors([a+b*v for v in tx])),
               'power':fmean(errors([math.exp(c)*v**d for v in tx]))}
    rows={}
    for name,tokens in sorted(entries.items()):
        try:
            values=[float(calculate(tokens,{'a':F(v)})) for v,_ in task['samples']+truth['samples']]
            if not all(math.isfinite(p) and p>0 for p in values):raise ValueError()
            pred=values[12:]
            err=errors(pred)
            mean=fmean(err)
            reason='qualified'
            if max(err)>.05:reason='tolerance'
            elif mean+1e-12>=min(baselines.values()):reason='baseline'
            penalty=max(0,len(tokens)-10)*.005
            value=(1-mean)*(1-penalty) if reason=='qualified' else 0.
            rows[name]=dict(predictions=pred,mape=mean,worst=max(err),reason=reason,credit=value)
        except (ArithmeticError,ValueError,TypeError):
            rows[name]=dict(reason='invalid' if tokens else 'no answer',credit=0.)
    groups=allocate(rows,owners,per_case=per_case,families=families)
    return dict(baselines=baselines,miners=rows,groups=groups)

def score(tasks,truth,receipts,owners=None,*,per_case=True, families=False):
    cases=[evaluate(t,h,{k:p['answers'][i] if p else [] for k,p in receipts.items()},owners,per_case=per_case,families=families is True)
           for i,(t,h) in enumerate(zip(tasks,truth,strict=True))]
    if families=='round-v4':
        from contribution import apply
        if not per_case or owners is None:
            raise ValueError('Registered owners required')
        apply(cases,receipts,owners,allocate)
    incomplete=not per_case and any(p is None for p in receipts.values())
    if incomplete:
        for c in cases:
            for row in c['miners'].values():row['share']=0.
    board={}
    for k in sorted(receipts):
        rows=[c['miners'][k] for c in cases]
        board[k]=dict(qualified=sum(m['credit']>0 for m in rows),
                      credit=fmean(m['credit'] for m in rows),
                      share=fmean(m['share'] for m in rows))
    return dict(cases=cases,board=board,unallocated=1. if incomplete else sum(c['groups']==0 for c in cases)/len(cases))
