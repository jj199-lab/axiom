"""Offline comparisons only. No wallets or chain calls."""
import json, math, statistics
from pressure import generate,solve,score

def sample(prefix,i):
    train,truth=generate(prefix+str(i),('check22-' if prefix=='review22-' else 'unseen23-')+str(i))
    replies={k:dict(answers=[solve(t,k) for t in train]) for k in ('search','relative','basic','constant')}
    for digits in range(2,6):
        answers=[]
        for original in replies['search']['answers']:
            a=original.copy()
            for idx in (0,3):
                a[idx]=str(round(int(a[idx]),digits-6))
            answers.append(a)
        replies[str(digits)]=dict(answers=answers)
    return train,truth,replies

def run(prefix,n=50):
    values={k:[] for k in ('base','v22','v23')}
    merged=0
    abstained=dict.fromkeys(values,0)
    for i in range(n):
        t,h,p=sample(prefix,i)
        for key in values:
            entries={k:v for k,v in p.items() if key!='base' or not k.isdigit()}
            r=score(t,h,entries,{k:k for k in entries},families=True if key=='v22' else 'round-v4')
            for c in r['cases']:
                m=c['miners']
                expected=int(any(v['credit']>0 for v in m.values()))
                abstained[key]+=1-expected
                assert math.isclose(sum(x['share'] for x in m.values()),expected,abs_tol=1e-12)
                if key=='base':
                    merged+=int(expected and m['relative'].get('representative')==m['search'].get('representative'))
                values[key].append(m['relative']['share'])
    return dict(unallocated=abstained,cases=8*n,joined_reference_cases=merged,
                mean_percent={k:100*statistics.mean(v) for k,v in values.items()},
                losses_over_one_point={k:sum(x-y>.01 for x,y in zip(values['base'],values[k])) for k in ('v22','v23')},
                minimum_percent=100*min(values['v23']))

if __name__=='__main__':
    print(json.dumps({k:run(k) for k in ('review22-','fresh23-','reserve23-')},indent=2))
