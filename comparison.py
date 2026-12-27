"""Paired, deterministic offline pressure benchmark. No wallets or network."""
import json
from pathlib import Path
from statistics import fmean
import pressure

POLICIES = ('search', 'relative')
ROOT = Path(__file__).resolve().parent

def relative(samples):
    """Weighted regression of y/x on x, minimizing squared relative residuals."""
    from fractions import Fraction
    points = [(Fraction(x), Fraction(y)/Fraction(x)) for x,y in samples]
    weights = [1/z**2 for x,z in points]
    def average(values):
        return sum(w*v for w,v in zip(weights,values,strict=True))/sum(weights)
    center = average(x for x,z in points)
    variance = average((x-center)**2 for x,z in points)
    if not variance:
        return []
    slope = average((x-center)*z for x,z in points)/variance
    offset = average(z for x,z in points)-slope*center
    tokens = []
    for coefficient in (offset,slope):
        value = coefficient.limit_denominator(100_000_000)
        if not 0 < value.numerator < 10**10:
            return []
        tokens.extend([str(value.numerator),str(value.denominator),'/'])
    return tokens + ['a','*','+','a','*']

def paired_round(i):
    tasks, hidden = pressure.generate(f'comparison-{i}', f'holdout-{i}')
    rows = []
    for task,truth in zip(tasks,hidden,strict=True):
        fits = {name:pressure.solve(task,name) for name in POLICIES}
        rows.append(pressure.evaluate(task,truth,fits,{'search':0,'relative':1})['miners'])
    return {name:dict(mape=fmean(case[name]['mape'] for case in rows),
                      share=fmean(case[name]['share'] for case in rows),
                      qualified=sum(case[name]['credit']>0 for case in rows))
            for name in POLICIES}

def benchmark():
    rounds = [paired_round(i) for i in range(100)]
    summary = {}
    for name in POLICIES:
        other = next(p for p in POLICIES if p!=name)
        summary[name] = dict(mape=fmean(r[name]['mape'] for r in rounds),
                             share=fmean(r[name]['share'] for r in rounds),
                             qualified=sum(r[name]['qualified'] for r in rounds),
                             wins=sum(r[name]['mape']<r[other]['mape'] for r in rounds))
    return dict(summary=summary,rounds=rounds)

if __name__=='__main__':
    data=benchmark()
    (ROOT/'comparison.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(json.dumps(data['summary'],indent=2))
