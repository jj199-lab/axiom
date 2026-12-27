"""Offline counterfactual comparison. No new signatures or transactions."""
import argparse
import json
from pathlib import Path
from statistics import fmean
import operator760
import pressure

ROOT=Path(__file__).resolve().parent
ARCHIVES={'registered':'1ecb631f04eb7c4b9d052ae3551a4bce63a24f7c035d910d3c0fc372f764d96c',
          'cycle14':'f420b933d73efd33e3f884a8b096ddb96c2091db9f800d54ef8b4c6bc9cdefb8'}

def compare(srtk=False):
    samples=[]
    for folder,pin in ARCHIVES.items():
        report=operator760.bundle(next((ROOT/'evidence'/folder).glob('*.report.json')),pin)
        tasks,truth=pressure.generate(report['secret'],report['target_hash'])
        for i,(task,hidden) in enumerate(zip(tasks,truth,strict=True)):
            answers={k:v['answers'][i] for k,v in report['receipts'].items()}
            samples.append((pin[:16]+'-'+str(i),task,hidden,answers))
    scenarios={}
    for label,n,separate in [('one_guest',1,False),('three_one_coldkey',3,False),('three_distinct',3,True)]:
        result={}
        for version in ['legacy','v18']:
            rows=[]
            shares=[]
            for case,task,hidden,answers in samples:
                guests={f'guest{i}':answers['search'] for i in range(n)}
                owners={k:'reference' for k in answers}
                owners.update({k:k if separate else 'guest' for k in guests})
                scores=pressure.evaluate(task,hidden,{**answers,**guests},owners if version=='v18' else None,per_case=False)['miners']
                total=sum(scores[k]['share'] for k in guests)
                shares.append(total)
                rows.extend([dict(case=case,strategy='field',per_hotkey=scores['search']['share'],hotkeys=1),
                             dict(case=case,strategy='splitter' if n>1 else 'copier',per_hotkey=total/n,hotkeys=n)])
            result[version]=dict(mean_guest_share=fmean(shares),rows=rows)
            if srtk:
                from redteam.incentive_ci import derive_measured_overrides
                result[version]['adapter']=derive_measured_overrides(rows,attack_counts={'sybil':n}).overrides
        scenarios[label]=result
    return dict(simulation=True,archives=ARCHIVES,cases=len(samples),scenarios=scenarios)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--srtk',action='store_true')
    print(json.dumps(compare(parser.parse_args().srtk),indent=2,allow_nan=False))
