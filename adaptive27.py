"""Offline rolling-origin selection over a fixed set of dimensionless features."""
import json
from fractions import Fraction as F
from statistics import fmean
import benchmark25 as bench
from science import rational
from mathcore import calculate

FEATURES = ('a', '1 a /', 'a a *', '1 a a * /', 'a 1 a + /', 'a a * 1 a a * + /')


def predict(tokens, x):
    return float(calculate(tokens, {'a': str(x)}))


def fit(feature, rows):
    xs = [calculate(feature.split(), {'a': str(x)}) for x, y in rows]
    ys = [F(str(y)) for x, y in rows]
    mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
    slope = sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
    bias = my-slope*mx
    # rational encodes magnitude. For a negative slope subtract the product.
    product = feature.split()+rational(slope)+['*']
    offset = rational(bias)
    if slope < 0:
        if bias <= 0:
            raise ValueError('Nonpositive fit')
        return offset+product+['-']
    return product+offset+['+' if bias >= 0 else '-']


def select(train, vle):
    if len(train)<3 or any(x>=u for (x,_),(u,_) in zip(train,train[1:])):
        raise ValueError('Need three increasing inputs')
    candidates = []
    for feature in FEATURES:
        try:
            errors = []
            for i in range(2,len(train)):
                x,y = train[i]
                p = predict(fit(feature,train[:i]),x)
                if p<=0 or (vle and p>1):
                    raise ValueError('Outside domain')
                errors.append(abs(p/y-1))
            tokens = fit(feature,train)
            candidates.append(dict(feature=feature, tokens=tokens, validation=fmean(errors)))
        except (ValueError,ZeroDivisionError):
            continue
    return sorted(candidates,key=lambda c:(c['validation'],len(c['tokens']),c['feature']))


def evaluate(name, pairs):
    ref = bench.evaluate(name,pairs)
    x0,y0 = ref['scale']
    train = [(x/x0,y/y0) for x,y in sorted(pairs)[:ref['training']]]
    vle = name.startswith('VLE')
    choices = select(train,vle)
    models = ref['models']
    result = dict(series=name, scale=ref['scale'], held=ref['held'], choices=choices,
                  search=models['Search']['mape'], search_valid=models['Search']['valid'],
                  baseline_valid=[models[k]['valid'] for k in ('Linear','Power')],
                  baselines=[models[k]['mape'] for k in ('Linear','Power')],
                  qualified=False,credit=0,valid=False)
    if not choices:
        return dict(result, reason='Abstained')
    tokens = choices[0]['tokens']
    predictions = [y0*predict(tokens,x/x0) for x,y in ref['held']]
    errors = [abs(p/y-1) for p,(x,y) in zip(predictions,ref['held'])]
    valid = all(p>0 and (not vle or p<=1) for p in predictions)
    grade = bench.score(errors,result['baselines'],len(tokens))
    reasons = []
    if not valid:
        reasons.append('Invalid prediction')
    if not all(models[k]['valid'] for k in ('Linear','Power')):
        reasons.append('Invalid baseline')
    if max(errors)>0.05+1e-12:
        reasons.append('Above 5%')
    if fmean(errors)>=min(result['baselines'])-1e-12:
        reasons.append('Baseline not beaten')
    if reasons:
        grade.update(qualified=False,credit=0)
    result.update(grade)
    return dict(result, valid=valid, predictions=predictions, mape=fmean(errors),
                worst=max(errors), reason=' · '.join(reasons) or 'Qualified')


def report():
    return [evaluate(k,v) for k,v in bench.load().items()]


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False,separators=(',',':')))
