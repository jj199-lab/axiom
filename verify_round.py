import json, sys
from proof import verify
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
tasks=[{k:v for k,v in t.items() if k!='audit'} for t in r['tasks']]
seen=set()
for m in r['miners']:
    p=m.get('receipt')
    if not p or p['key'] in seen:
        raise SystemExit('Missing or repeated identity')
    verify(tasks=tasks,**p)
    if p['answers']!=[c['tokens'] for c in m['checks']]:
        raise SystemExit('Graded answers differ from signed answers')
    seen.add(p['key'])
    print(m['name'],p['key'][:12],'verified')
if not seen: raise SystemExit('No replies')
