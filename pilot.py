"""Local screening of an existing K(Re) correlation for one pipeline."""
import argparse
import csv
import json
import math
from statistics import fmean
import experiment as ex

def read(stream):
    reader=csv.DictReader(stream,strict=True)
    if reader.fieldnames!=['Re','K']:
        raise ValueError('Expected Re,K header')
    rows=[]
    for row in reader:
        if None in row or not all(row.values()):
            raise ValueError('Incomplete or extra data')
        point={key:float(value) for key,value in row.items()}
        if not all(math.isfinite(x) and x>0 for x in point.values()):
            raise ValueError('Require finite positive Re and K')
        rows.append(point)
    return rows

def evaluate(rows):
    levels=sorted({r['Re'] for r in rows})
    if len(levels)<6:
        raise ValueError('Need at least six distinct flows')
    cutoff=levels[-math.ceil(len(levels)/3)]
    train=[r for r in rows if r['Re']<cutoff]
    test=[r for r in rows if r['Re']>=cutoff]
    errors={}
    for power,name in enumerate(('Linear','Power law')):
        a,b=ex.fit(train,power)
        predictions=[a*r['Re']**b if power else a+b*r['Re'] for r in test]
        errors[name]=relative(test,predictions)
    tokens=ex.reference(train)
    values=[float(ex.calculate(tokens,{'Re':str(r['Re'])})) for r in test]
    candidate=relative(test,values)
    outcome=ex.score(candidate,[fmean(v) for v in errors.values()],len(tokens))
    errors['Candidate']=candidate
    return dict(train=len(train),held_out=len(test),first_test_Re=cutoff,tokens=tokens,
                mape={k:fmean(v) for k,v in errors.items()},errors=errors,**outcome)

def relative(rows,predictions):
    if not all(math.isfinite(x) and x>0 for x in predictions):
        raise ValueError('Invalid model prediction, no comparison possible')
    return [abs(p/r['K']-1) for p,r in zip(predictions,rows,strict=True)]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('csv_path',nargs='?')
    args=parser.parse_args()
    if args.csv_path:
        with open(args.csv_path,newline='',encoding='utf-8-sig') as stream:
            rows=read(stream)
    else:
        rows=ex.measurements()
    print(json.dumps(evaluate(rows),indent=2,allow_nan=False))
