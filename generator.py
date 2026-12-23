"""Fresh, unit-consistent formulas for each round."""
import random
from itertools import permutations
from dimensions import dimension

BASE = [(1,0,0,0), (0,1,0,0), (0,0,1,0), (0,0,0,1), (1,0,-1,0), (0,3,0,0), (0,0,0,0)]
CONSTANTS = ['2', '100', '3600']
OPS = '+-*/'
UNITS = ('kg', 'm', 'h', 'K')

def shapes(constants=True):
    """Every formula in the search space, as postfix tokens."""
    for x, y, z in permutations('abc'):
        for p in OPS:
            for q in OPS:
                for core in ([x, y, p, z, q], [z, x, y, p, q]):
                    yield core
                    if constants:
                        for k in CONSTANTS:
                            yield core + [k, '*']
                            yield core + [k, '/']

def output_dim(tokens, spec):
    stack = []
    for t in tokens:
        if t in 'abc' and len(t) == 1:
            stack.append(spec['abc'.index(t)])
        elif t.isdigit():
            stack.append((0,0,0,0))
        else:
            v, u = stack.pop(), stack.pop()
            if t in '+-':
                if u != v:
                    return None
                stack.append(u)
            else:
                sign = 1 if t == '*' else -1
                stack.append(tuple(i + sign * j for i, j in zip(u, v)))
    return stack[0]

def unit(d):
    parts = [n if e == 1 else f'{n}^{e}' for n, e in zip(UNITS, d) if e]
    return ' '.join(parts) or 'dimensionless'

FORMULAS = list(shapes())

def make_task(rng, number):
    while True:
        tokens = rng.choice(FORMULAS)
        inputs = [rng.choice(BASE) for _ in 'abc']
        out = output_dim(tokens, inputs)
        if out is None:
            continue
        spec = (*inputs, out)
        assert dimension(tokens, spec) == 'Pass'
        return dict(
            name=f'Unknown law {number}',
            labels=' · '.join(f'Input {v} [{unit(d)}]' for v, d in zip('abc', inputs)),
            units=unit(out), spec=spec, formula=tokens)


from mathcore import calculate
from legacy import TASKS,SPECS

ENGINEERING = [
 'a b * c /','a b * a c + /','a b * c * 3600 /','a b * c *',
 'a b * 100 / c +','a b - c *','a b c / +','a b c * +',
 'a b + c *','a b c + /','a b - c - a / 100 *'
]

def fingerprint(expr):
    # Equal rational functions agree at every shared regular probe.
    return tuple(calculate(expr,dict(a=a,b=b,c=c)) for a,b,c in
                 [(17,5,3),(101,11,7),(31,19,5),(47,13,23)])

def make_tasks(seed):
    rng=random.Random(f'tasks:{seed}')
    result=[]
    seen=set()
    for i in rng.sample(range(len(ENGINEERING)),4):
        name,labels,units,_=TASKS[i]
        formula=ENGINEERING[i].split()
        result.append(dict(name=name,labels=labels,units=units,spec=SPECS[i],formula=formula,engine=i))
        seen.add(fingerprint(formula))
    while len(result)<8:
        task=make_task(rng,len(result)-3)
        key=fingerprint(task['formula'])
        if key not in seen:
            seen.add(key)
            result.append(dict(task,engine=None))
    return result
