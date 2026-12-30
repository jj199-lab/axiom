"""Synthetic owner and copy sweep. Never signs, connects or submits."""
import json
import math
import pressure
from attribution24 import describe
from study23 import sample


def run():
    summary = []
    for seed in range(10):
        train, truth, replies = sample('allocation-review-v1-', seed)
        original = {k:v for k,v in replies.items() if not k.isdigit()}
        owners = {name:('external' if name=='relative' else 'reference') for name in original}
        def assess(entries, keys):
            scores = pressure.score(train,truth,entries,keys,families='round-v4')
            for case in scores['cases']:
                paid = [keys[k] for k,v in case['miners'].items() if v['share']>0]
                if len(set(paid))!=len(paid):
                    raise ValueError('Owner paid twice in a case')
            board = scores['board']
            if not math.isclose(sum(v['share'] for v in board.values())+scores['unallocated'],1,abs_tol=1e-12,rel_tol=0):
                raise ValueError('Budget drift')
            return board['relative']['share'],describe(scores,keys)['review']
        base, _ = assess(original,owners)
        for distinct in (False,True):
            for count in (1,2,4,8):
                copies = {f'copy{i}':original['search'] for i in range(count)}
                entries = {**original,**copies}
                keys = {**owners,**{k:k if distinct else 'reference' for k in copies}}
                share,flag = assess(entries,keys)
                if abs(share-base)>1e-12 or flag!=distinct:
                    raise ValueError((seed,count,distinct,share,base,flag))
                summary.append((abs(share-base),flag))
    return dict(seeds=10,copy_counts=[1,2,4,8],scenarios=len(summary),
                cross_owner_reviews=sum(flag for delta,flag in summary),
                largest_relative_share_change=max(delta for delta,flag in summary))


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
