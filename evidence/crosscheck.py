"""Independent numerical check of this one fixture. Requires NumPy, no AXIOM imports."""
import hashlib
import json
import operator
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
raw = (ROOT / 'evidence/field-2dcb17c205553869.json').read_bytes()
if hashlib.sha256(raw).hexdigest() != 'a478e3631444510945455ff3f08c184b90f5786bb04b34fc7395e413f0f824da':
    raise ValueError('Unexpected fixture')
r = json.loads(raw)

def compare(a, b):
    np.testing.assert_allclose(a, b, rtol=1e-10, atol=1e-10, equal_nan=False)

def predict(tokens, x):
    ops = {'+':operator.add, '-':operator.sub, '*':operator.mul, '/':operator.truediv}
    stack = []
    for t in tokens:
        if t in ops:
            right, left = stack.pop(), stack.pop()
            stack.append(ops[t](left, right))
        else:
            stack.append(x if t == 'a' else float(t))
    value, = stack
    return np.broadcast_to(value, x.shape)

def baselines(x, y, n):
    for log in (False, True):
        z, t = (np.log(x), np.log(y[:n])) if log else (x, y[:n])
        design = np.column_stack((np.ones(len(z)), z))
        coefficients = np.linalg.lstsq(design[:n], t, rcond=None)[0]
        fitted = design @ coefficients
        yield np.exp(fitted) if log else fitted

hin, hout, q, nu = np.loadtxt(ROOT/'pipeline.csv', delimiter=',', skiprows=1).T
velocity = q / (np.pi * (.0486/2)**2)
series = [(.0486*velocity/nu, 19.58*(hin-hout)/velocity**2, 4)]
yacht = np.loadtxt(ROOT/'yacht_hydrodynamics.data')
np.testing.assert_equal(yacht.shape, (308,7))
for hull in yacht.reshape(22,14,7):
    compare(hull[:,:5], np.tile(hull[0,:5], (14,1)))
    compare(hull[:,5], np.arange(125,451,25)/1000)
    series.append((hull[:,5], hull[:,6], 10))
stats = {}
reasons = {}
for i, ((x,y,n), case) in enumerate(zip(series,r['results']['cases'],strict=True)):
    compare(case['rows'], np.column_stack([x,y]))
    np.testing.assert_equal(case['train'], n)
    models = dict(zip(['Linear','Power law'],baselines(x,y,n)))
    for miner, receipt in r['receipts'].items():
        models[miner] = predict(receipt['answers'][i],x)
    scores = {}
    errors = {}
    for name,p in models.items():
        recorded = case['models'][name]
        compare(recorded['predictions'],p)
        e = np.abs(p[n:]-y[n:])/y[n:]
        compare(recorded['errors'],e)
        errors[name] = e.mean()
        compare(recorded['mape'],e.mean())
        valid = bool(np.all(p>0))
        passed = False
        credit = 0
        if name in r['receipts']:
            length = len(r['receipts'][name]['answers'][i])
            passed = bool(valid and e.max()<=.05+1e-12 and
                          e.mean()+1e-12<min(errors['Linear'],errors['Power law']))
            credit = (100-e.mean()*100)*(1-.005*max(length-10,0)) if passed else 0
            compare(credit,recorded['credit'])
            np.testing.assert_equal(recorded['qualified'],passed)
            np.testing.assert_equal(recorded.get('invalid',False),not valid)
            if passed:
                scores[name]=credit
            if i:
                reasons.setdefault(name,[]).append([not valid, e.max()>.05, e.mean()>=min(errors['Linear'],errors['Power law'])])
        if i:
            stats.setdefault(name,[]).append([e.mean(),credit,int(passed)])
    np.testing.assert_equal(case['winners'],[k for k,v in scores.items() if v==max(scores.values())])
for name, rows in stats.items():
    v=r['results']['yachts'][name]
    avg=np.mean(rows,axis=0)
    compare([v['mape'],v['mean_credit'],v['qualified']],[avg[0],avg[1],sum(row[2] for row in rows)])
print('Matched 23 series, 1,570 predictions and 450 held-out errors')
for name, flags in reasons.items():
    print(name,'hulls with nonpositive value / tolerance failure / baseline failure',np.sum(flags,axis=0))
x,y,n=series[0]
a,b=np.linalg.lstsq(np.column_stack([100000/x[:n],np.ones(n)]), y[:n], rcond=None)[0]
compare(np.round([a,b],4), [5.6395,39.9112])
compare(predict(r['receipts']['search']['answers'][0],x), np.round(a,4)*100000/x+np.round(b,4))
print('Reproduced reciprocal coefficients on the four training points')
