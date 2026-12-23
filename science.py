"""Synthetic noisy coefficient fitting. Inputs are normalized, dimensionless."""
from fractions import Fraction as F
from itertools import permutations
from mathcore import calculate

FEATURES = ['a b * c +','a b + c *','a a * b * c +','a b * b * c +','a b * c /','a b c + /','a b * c *','a a * b + c +']
ZERO=(0,0,0,0)
def make_noisy(r):
    for i,feature in enumerate(r.sample(FEATURES,3)):
        slope=r.randint(25,450)
        bias=r.randint(1,15)
        yield dict(name=f'Noisy fit {i+1}',spec=(ZERO,)*4,engine=None,
                   formula=feature.split()+[str(slope),'100','/','*',str(bias),'+'],
                   labels='Scale A · Scale B · Scale C',units='normalized',noisy=True)

def rational(x):
    n=round(abs(x)*10000)
    if n>9999999999:raise ValueError('coefficient too large')
    return [str(n),'10000','/']

def regress(task,full):
    # One-feature least squares with intercept. Select by training residual only.
    examples=task['examples']
    y=[F(e['y']) for e in examples]
    mean=sum(y)/len(y)
    best=(float('inf'),[])
    candidates=[[x] for x in 'abc']
    if full:
        for perm in permutations('abc'):
            for f in FEATURES:
                candidates.append([perm['abc'.index(t)] if t in 'abc' else t for t in f.split()])
    for expr in candidates:
        x=[calculate(expr,e['x']) for e in examples]
        center=sum(x)/len(x)
        var=sum((v-center)**2 for v in x)
        if not var:continue
        slope=sum((v-center)*(z-mean) for v,z in zip(x,y))/var
        bias=mean-slope*center
        try:
            model=expr+rational(slope)+['*']+rational(bias)+['+' if bias>=0 else '-']
        except ValueError:continue
        if slope<0:continue
        loss=sum((calculate(model,e['x'])-z)**2 for e,z in zip(examples,y))
        best=min(best,(loss,model))
    return best[1]

def relative(predicted,actual):
    return abs(predicted-actual)/max(F(1),abs(actual))

def allocate(miners):
    # Identical scored predictions share one group's maximum merit.
    groups={}
    for m in miners:
        m['score']=m['points']/192
        m['merit']=m['score']**2
        groups.setdefault(m['behavior'],[]).append(m)
    pool=sum(max(m['merit'] for m in g) for g in groups.values())
    for g in groups.values():
        denom=sum(m['merit'] for m in g)
        cap=max(m['merit'] for m in g)
        for m in g:
            m['group_size']=len(g)
            m['weight']=cap/pool*m['merit']/denom if pool and denom else 0
    return miners
