import json,sys,hashlib
from pathlib import Path
from audit import audit,require,unique
from proof import verify

def check(path):
    raw=Path(path).read_bytes()
    r=json.loads(raw,object_pairs_hook=unique)
    if 'version' not in r:
        require(hashlib.sha256(raw).hexdigest()=='01d65e05402f983048317e31cee0b662173d3dd1fb875a4aee20aa2aa076371b','Unrecognized legacy evidence')
        tasks=[{k:v for k,v in t.items() if k!='audit'} for t in r['tasks']]
        for m in r['miners']:verify(tasks=tasks,**m['receipt'])
        print('Archived checkpoint digest and signatures verified')
    elif 'network' in r or 'validator_signature' in r:
        from subnet760 import validate
        validate(r)
        print('Testnet-format trial verified against embedded keys. Chain state requires separate confirmation.')
    else:
        audit(r)
        print('Local round verified. No registered identity asserted.')
    return r

if __name__=='__main__':
    try:check(sys.argv[1])
    except Exception as e:sys.exit('REJECTED '+str(e))
