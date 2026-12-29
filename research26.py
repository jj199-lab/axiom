"""Offline, fixed-range comparison. Timing is observational, never a subnet input."""
import json
import math
import platform
import statistics
import time

import benchmark25 as b

METHODS = ('Linear', 'Power', 'Basic', 'Search')


def run(name, pairs, stage, repeats=9):
    rows = sorted(pairs)
    cut = len(rows)*2//3
    size = (cut//2, 3*cut//4, cut)[stage]
    train, held = rows[:size], rows[cut:]
    if size < 2 or len({x for x, _ in rows}) != len(rows):
        raise ValueError('Invalid split')
    vle = name.startswith('VLE')
    inverse = name.startswith('friction') or name == 'pump'
    x0, y0 = (1, 1) if vle else train[0]
    data = [dict(Re=x/x0, K=y/y0) for x, y in train]

    def features(u):
        return dict(a=str(1/u if inverse else u), b=1, c=1)

    def fit(method):
        if method in ('Power', 'Linear'):
            return b.fit(data, method == 'Power')
        examples = [dict(x=features(r['Re']), y=str(r['K'])) for r in data]
        return b.regress(dict(examples=examples), method == 'Search')

    fits = {m: fit(m) for m in METHODS}
    timings = {m: [] for m in METHODS}
    for i in range(repeats):
        j = i % len(METHODS)
        for m in METHODS[j:] + METHODS[:j]:
            start = time.process_time_ns()
            result = fit(m)
            elapsed = time.process_time_ns()-start
            if result != fits[m]:
                raise ValueError('Fit changed on repeat')
            timings[m].append(elapsed/1000)

    models = {}
    for m, params in fits.items():
        predictions = []
        for x, _ in held:
            u = x/x0
            if m == 'Linear':
                v = params[0]+params[1]*u
            elif m == 'Power':
                v = params[0]*u**params[1]
            else:
                v = float(b.calculate(params, features(u)))
            predictions.append(v*y0)
        errors = [abs(p/y-1) for p, (_, y) in zip(predictions, held)]
        valid = all(math.isfinite(p) and p > 0 and (not vle or p <= 1)
                    for p in predictions)
        models[m] = dict(fit=params, predicted=predictions, valid=valid,
                         mape=statistics.fmean(errors), worst=max(errors),
                         samples=timings[m], us=statistics.median(timings[m]))
        if m in ('Basic','Search'):
            length = len(params)+2*int(inverse)*params.count('a')
            grade = b.score(errors, [models[k]['mape'] for k in METHODS[:2]], length)
            if not valid or not all(models[k]['valid'] for k in METHODS[:2]):
                grade.update(qualified=False, credit=0)
            models[m].update(grade, length=length)
    eligible = [m for m in METHODS if models[m]['valid']]
    best = min((models[m]['mape'] for m in eligible), default=None)
    leaders = [m for m in eligible if models[m]['mape'] <= best+1e-12]
    return dict(series=name, stage=stage, train=train, held=held, models=models,
                leaders=leaders, scale=[x0,y0], inverse=inverse)


def study():
    return dict(source_sha256=b.SHA, python=platform.python_version(),
                system=platform.system(), cpu=platform.machine(),
                runs=[run(n, rows, i) for n, rows in b.load().items() for i in range(3)])


if __name__ == '__main__':
    print(json.dumps(study(), allow_nan=False, separators=(',', ':')))
