"""Replay public experimental series offline. No weight changes."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

from experiment import fit, score
from science import regress
from mathcore import calculate

DATA = Path(__file__).with_name('measurements25.csv')
SHA = 'e38be23d73b379528fb8c0cb76e7e2248beb6ce29dd12ef4083ac815ff6487b2'


def load(path=DATA):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Measurement checksum mismatch')
    groups = {}
    for name, x, y in list(csv.reader(raw.decode().splitlines()))[1:]:
        groups.setdefault(name, []).append((float(x), float(y)))
    return groups


def evaluate(name, pairs):
    rows = sorted(pairs)
    cut = len(rows) * 2 // 3
    if len(set(x for x, _ in rows)) != len(rows) or cut < 2:
        raise ValueError('Invalid range split')
    vle = name.startswith('VLE')
    inverse = name.startswith('friction') or name == 'pump'
    x0, y0 = (1, 1) if vle else rows[0]
    train = [dict(Re=x/x0, K=y/y0) for x, y in rows[:cut]]

    def features(u):
        return dict(a=str(1/u if inverse else u), b=1, c=1)

    examples = [dict(x=features(r['Re']), y=str(r['K'])) for r in train]
    tokens = regress(dict(examples=examples), True)
    models = {}
    for key in ('Linear', 'Power', 'Search'):
        if key != 'Search':
            a, b = fit(train, key == 'Power')
        predictions = []
        for x, _ in rows[cut:]:
            u = x/x0
            if key == 'Search':
                pred = float(calculate(tokens, features(u)))
            else:
                pred = a+b*u if key == 'Linear' else a*u**b
            predictions.append(pred*y0)
        errors = [abs(p/y-1) for p, (_, y) in zip(predictions, rows[cut:])]
        valid = all(math.isfinite(p) and p > 0 and (not vle or p <= 1)
                    for p in predictions)
        models[key] = dict(predictions=predictions, errors=errors, mape=fmean(errors),
                           valid=valid, fit=tokens if key == 'Search' else [a, b])
    length = len(tokens) + 2*int(inverse)*tokens.count('a')
    result = score(models['Search']['errors'], [models[k]['mape'] for k in ('Linear','Power')], length)
    if not all(m['valid'] for m in models.values()):
        result.update(qualified=False, credit=0)
    return dict(series=name, training=cut, held=rows[cut:], models=models,
                inverse=inverse, scale=[x0,y0], length=length, **result)


def report():
    return json.loads(json.dumps([evaluate(n, v) for n,v in load().items()], allow_nan=False))


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
