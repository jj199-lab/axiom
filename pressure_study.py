"""Offline policy checks over deterministic simulator seeds, without signed network sessions."""
import json
from pressure import generate, evaluate, solve

def study(rounds=30):
    qualified={k:0 for k in ('fit','stale','public','basic','constant','near')}
    credited=0
    for i in range(rounds):
        tasks,truth=generate('study-'+str(i),'after-'+str(i))
        old=generate('study-'+str(i-1))[0]
        for t,h,prev in zip(tasks,truth,old):
            fit=solve(t,'search')
            entries=dict(fit=fit, stale=solve(prev,'search'),
                         public='100000 a / 56395 10000 / * 399112 10000 / +'.split(),
                         basic=solve(t,'basic'),constant=solve(t,'constant'),
                         near=fit+['1001','1000','/','*'])
            rows=evaluate(t,h,entries)['miners']
            for k,m in rows.items():qualified[k]+=int(m['credit']>0)
            if rows['near']['credit'] and rows['fit']['credit']:
                if rows['near']['group']!=rows['fit']['group']:raise AssertionError('Duplicate group mismatch')
                credited+=1
    return dict(rounds=rounds,cases=rounds*8,qualified=qualified,coqualified_and_grouped=credited)

if __name__=='__main__':print(json.dumps(study(),indent=2))
