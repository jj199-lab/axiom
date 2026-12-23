"""Public six-point pipeline benchmark. No chain writes or synthetic score changes."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from statistics import fmean
from mathcore import calculate
from science import regress
from wire import unique

DATA = Path(__file__).with_name('pipeline.csv')
SHA = 'c46cb833ab9c7d40d10342bd1870a1c9ea0e8754d27b7717172ff3bcb47a0c31'
SOURCE = 'https://doi.org/10.3390/mca25030056'
TOL = .05

def measurements(path=DATA):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Unexpected measurements')
    rows = []
    for i, row in enumerate(csv.DictReader(raw.decode().splitlines()), 1):
        hin, hout, q, nu = map(float, row.values())
        speed = 4*q/(math.pi*.0486**2)
        rows.append(dict(row=i, raw=row, Re=speed*.0486/nu, K=2*9.79*(hin-hout)/speed**2))
    rows.sort(key=lambda r:r['Re'])
    if len(rows)!=6 or rows[3]['Re']>=rows[4]['Re']:
        raise ValueError('Invalid range split')
    return rows

def fit(train, power):
    transform = math.log if power else float
    x = [transform(r['Re']) for r in train]
    y = [transform(r['K']) for r in train]
    mx, my = fmean(x), fmean(y)
    slope = sum((a-mx)*(b-my) for a,b in zip(x,y))/sum((a-mx)**2 for a in x)
    intercept = my-slope*mx
    return [math.exp(intercept) if power else intercept, slope]

def reference(train):
    # Existing single-feature miner accepts positive slopes. Use reciprocal Re.
    task = dict(examples=[dict(x=dict(a=str(100000/r['Re']),b=0,c=0),y=str(r['K'])) for r in train])
    tokens = regress(task,False)
    return [v for token in tokens for v in (['100000','Re','/'] if token=='a' else [token])]

def metrics(rows, values):
    if len(values)!=len(rows) or not all(math.isfinite(v) and v>0 for v in values):
        raise ValueError('Require one finite positive prediction per row')
    errors = [abs(v/r['K']-1) for v,r in zip(values[4:],rows[4:])]
    return dict(predictions=values,errors=errors,mape=fmean(errors))

def score(errors, baselines, length):
    # Treat numerical ties as failures.
    error = fmean(errors)
    passed = error < min(baselines)-1e-12 and max(errors)<=TOL+1e-12
    penalty = .005*max(0,length-10)
    return dict(qualified=passed,penalty=penalty,
                credit=100*(1-error)*(1-penalty) if passed else 0)

def report(tokens=None):
    rows = measurements()
    train = rows[:4]
    models = {}
    for power,name in enumerate(('Linear','Power law')):
        a,b = fit(train,power)
        values = [a*r['Re']**b if power else a+b*r['Re'] for r in rows]
        models[name] = dict(coefficients=[a,b],**metrics(rows,values))
    origin = 'Existing basic fit' if tokens is None else 'Submitted expression'
    if tokens is None:
        tokens = reference(train)
    try:
        values = [float(calculate(tokens,{'Re':str(r['Re'])})) for r in rows]
        result = metrics(rows,values)
        result.update(score(result['errors'],[m['mape'] for m in models.values()],len(tokens)))
    except (ArithmeticError,ValueError,TypeError):
        result = dict(qualified=False,credit=0,invalid=True)
    models['Candidate'] = dict(tokens=tokens,origin=origin,**result)
    return dict(version='pipeline-1',source=SOURCE,table=1,license='CC BY 4.0',sha256=SHA,
                diameter_m=.0486,gravity_m_s2=9.79,train_count=4,tolerance=TOL,rows=rows,models=models)

def verify(saved):
    candidate = saved['models']['Candidate']
    rebuilt = report(None if candidate['origin']=='Existing basic fit' else candidate['tokens'])
    def canonical(x):
        return json.dumps(x,sort_keys=True,allow_nan=False)
    if canonical(saved)!=canonical(rebuilt):
        raise ValueError('Experimental report differs from recomputed results')

if __name__=='__main__':
    if sys.argv[1:2]==['--verify']:
        verify(json.loads(Path(sys.argv[2]).read_text(),object_pairs_hook=unique))
        print('Public benchmark scores reproduced')
    else:
        print(json.dumps(report(sys.argv[1:] or None),indent=2,allow_nan=False))
