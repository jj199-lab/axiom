"""Independent offline replay of the AXIOM pump screen. Python 3.10+."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean, linear_regression
import sys


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def close(x, y):
    return type(x) in (int, float) and math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9)


def verify(report, expected=None):
    pin = hashlib.sha256(report['payload'].encode()).hexdigest()
    check(pin == report['sha256'] and (expected is None or expected == pin), 'Digest mismatch')
    data = json.loads(report['payload'])
    check(data['version'] == 'pump-1' and data['source'] in ('local','public'), 'Unknown protocol')
    train, test = data['train'], report['test']
    rows = train + test
    check(4 <= len(train) <= 500 and len(test) == math.ceil(len(rows)/3), 'Split')
    check(all(len(r)==2 and all(type(v) in (int,float) and 0<v<=1e8 for v in r)
              for r in rows), 'Invalid measurement')
    check(all(a[0]<b[0] for a,b in zip(rows,rows[1:])), 'Flow order')
    check(data['flows']==[q for q,_ in test], 'Target mismatch')
    if data['source']=='public':
        with Path(__file__).with_name('measurements25.csv').open() as file:
            original = sorted([float(q),float(h)] for name,q,h in csv.reader(file) if name=='pump')
        check(rows==original,'Public readings differ')
    else:
        check(expected is not None,'Append the digest recorded before revealing local measurements')
    predictions = data['predictions']
    names = ['Squared flow','Linear','Power']
    if 'Incumbent' in predictions:
        check(data['source']=='local', 'Unexpected incumbent')
        names.append('Incumbent')
    check(list(predictions)==names, 'Comparator mismatch')
    results = []
    for name in names:
        values = predictions[name]
        check(len(values)==len(test) and all(type(v) in (int,float) and math.isfinite(v) for v in values),'Predictions')
        if name=='Incumbent':
            check(all(0<v<=1e8 for v in values),'Invalid incumbent')
        else:
            xform = {'Power':math.log,'Squared flow':lambda q:q*q,'Linear':float}[name]
            yform = math.log if name=='Power' else float
            slope, offset = linear_regression([xform(q) for q,h in train],[yform(h) for q,h in train])
            for value,(q,_) in zip(values,test):
                fitted = slope*xform(q)+offset
                check(close(value,math.exp(fitted) if name=='Power' else fitted),'Fit mismatch')
        errors = [100*abs(v/h-1) for v,(_,h) in zip(values,test)]
        results.append((name,fmean(errors),max(errors),min(values)>0))
    for row,(name,avg,worst,valid) in zip(report['stats'],results,strict=True):
        check(row['name']==name and close(row['mean'],avg) and close(row['worst'],worst)
              and row['valid'] is valid,'Metric mismatch')
    verdict = 'Keep the baseline'
    if not all(r[3] for r in results):
        verdict = 'Withhold decision'
    elif results[0][1]+1e-10 < min(r[1] for r in results[1:]) and results[0][2]<=5:
        verdict = 'Advance to review'
    check(verdict==report['verdict'],'Decision mismatch')
    return verdict


if __name__=='__main__':
    if len(sys.argv) not in (2,3):
        sys.exit('Usage: python verify_pump.py REPORT.json [recorded-digest]')
    print('Replay passed —',verify(json.loads(Path(sys.argv[1]).read_text()),*sys.argv[2:]))
