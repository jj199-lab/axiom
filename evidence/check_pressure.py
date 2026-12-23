"""Numerical cross-check of the archived pressure trial. Uses only the standard library."""
from pathlib import Path
import json, math, hashlib, operator, random, statistics
from fractions import Fraction as Q

r=json.loads((Path(__file__).parent/'registered/pressure-1ecb631f04eb7c4b.report.json').read_bytes())

def stream(*items):
    seed=hashlib.sha256(json.dumps(['pressure-1',*items],separators=(',',':')).encode()).hexdigest()
    return random.Random(seed)

def predict(tokens,x):
    ops={'+':operator.add,'-':operator.sub,'*':operator.mul,'/':operator.truediv}
    stack=[]
    for t in tokens:
        if t in ops:
            y=stack.pop()
            stack.append(ops[t](stack.pop(),y))
        else:stack.append(x if t=='a' else Q(t))
    z,=stack
    return float(z)

def compare(a,b):
    if not math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-10):
        raise ValueError((a,b))

training=stream('training',r['secret'])
held=stream('holdout',r['secret'],r['target_hash'])
totals={k:[] for k in r['receipts']}
for i,case in enumerate(r['results']['cases']):
    a=training.randint(200,2400)
    b=training.randint(200,2400)
    def samples(gen,lo,count):
        for j in range(count):
            x=Q(gen.randint(lo+20*j,lo+20*j+19),1000)
            yield x,float((a*x+b*x*x)*gen.randint(9950,10050)/10000000)
    x,y=zip(*samples(training,260,12))
    tx,ty=zip(*samples(held,550,32))
    baseline=[]
    for key,xf,yf in [('linear',float,float),('power',math.log,math.log)]:
        slope,intercept=statistics.linear_regression(list(map(xf,x)),list(map(yf,y)))
        preds=[intercept+slope*xf(z) for z in tx]
        if key=='power':preds=list(map(math.exp,preds))
        baseline.append(statistics.mean(abs(v-w)/w for v,w in zip(preds,ty)))
        compare(baseline[-1],case['baselines'][key])
    for name,receipt in r['receipts'].items():
        expr=receipt['answers'][i]
        values=[predict(expr,z) for z in tx]
        result=case['miners'][name]
        for v,w in zip(values,result['predictions'],strict=True):compare(v,w)
        errors=[abs(v-w)/w for v,w in zip(values,ty)]
        avg=statistics.mean(errors)
        compare(avg,result['mape'])
        passed=min(values)>0 and all(predict(expr,z)>0 for z in x) and max(errors)<=.05 and avg+1e-12<min(baseline)
        credit=(1-avg)*(1-.005*max(0,len(expr)-10)) if passed else 0
        compare(credit,result['credit'])
        totals[name].append(credit)
for name,values in totals.items():
    compare(len(values),8)
    compare(statistics.mean(values),r['results']['board'][name]['credit'])
    print(name,sum(v>0 for v in values),'qualified, mean credit',statistics.mean(values))
