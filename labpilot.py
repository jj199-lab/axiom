"""Offline, two-stage laboratory evaluation. Never upload private CSV files."""
import argparse
import hashlib
import json
import math
from statistics import fmean
import experiment as ex
import pilot

def load(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return sorted(pilot.read(f), key=lambda r:(r['Re'],r['K']))

def freeze(train):
    if len({r['Re'] for r in train})<4:
        raise ValueError('Need at least four distinct training Reynolds numbers')
    tokens=ex.reference(train)
    if not tokens:
        raise ValueError('No candidate fit. Record an abstention.')
    fits=[ex.fit(train,power) for power in (False,True)]
    plan=['pipeline-v1',train,tokens,fits,ex.TOL,10,.005,1e-12]
    return hashlib.sha256(json.dumps(plan,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def review(train,test,expected):
    if freeze(train)!=expected:
        raise ValueError('Training record or model changed')
    low={r['Re'] for r in train}
    high={r['Re'] for r in test}
    if not high or min(high)<=max(low) or len(high)!=math.ceil((len(low)+len(high))/3):
        raise ValueError('Reserve the highest third of distinct Reynolds levels, rounded up')
    result=pilot.evaluate(train+test)
    if result['held_out']!=len(test):
        raise ValueError('Unexpected split')
    return dict(train_count=len(train),test_count=len(test),qualified=result['qualified'],
                mean_absolute_percent_error={k:100*v for k,v in result['mape'].items()},
                worst_candidate_percent=100*max(result['errors']['Candidate']))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('training_csv')
    parser.add_argument('--test')
    parser.add_argument('--expect')
    args=parser.parse_args()
    if (args.test is None)!=(args.expect is None):
        parser.error('Supply both --test and --expect or neither')
    train=load(args.training_csv)
    if args.test is None:
        print(freeze(train))
    else:
        print(json.dumps(review(train,load(args.test),args.expect),indent=2,allow_nan=False))

if __name__=='__main__':
    main()
