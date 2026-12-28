"""Round-scoped behavioral evidence. Equal outputs do not establish authorship."""
from collections import defaultdict
from math import fsum
from wire import digest

def describe(scores, owners):
    groups=defaultdict(list)
    for name in sorted(scores['board']):
        rows=[case['miners'][name] for case in scores['cases']]
        if not rows or any('predictions' not in row for row in rows):
            continue
        trace=[[float(v).hex() for v in row['predictions']] for row in rows]
        groups[digest(['axiom-behavior-v1',trace])].append(name)
    entries=[]
    for fingerprint,names in sorted(groups.items()):
        share=fsum(scores['board'][k]['share'] for k in names)
        count=len({owners[k] for k in names})
        entries.append(dict(fingerprint=fingerprint,members=names,owners=count,
                            proposed_share=share,review=count>1 and share>0))
    return dict(groups=entries,review=any(g['review'] for g in entries))

if __name__=='__main__':
    import contest,json
    pin='a10751fd36e8c6d2b4522c859e17f83b0ea0316f70c2f4643649c3caa5fdc52e'
    r=contest.file_json(contest.ROOT/'evidence/independent'/(pin[:16]+'.report.json'))
    contest.require(contest.verify(r,pin),'Signed replay failed')
    print(json.dumps(describe(r['results'],contest.owners_for(r['manifest'])),indent=2))
