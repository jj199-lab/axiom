"""Private offline comparison. No external requests or file writes."""
import json, sys, pathlib, math
import pressure, contest

def compare(path):
    r = json.loads(pathlib.Path(path).read_bytes())
    pin = 'a10751fd36e8c6d2b4522c859e17f83b0ea0316f70c2f4643649c3caa5fdc52e'
    if not contest.verify(r, pin):
        raise ValueError('Historical replay failed')
    tasks, truth = pressure.generate(contest.training_seed(r['secret'],r['training_block_hash']),r['target_hash'])
    baseline = r['results']['board']['peer_4']['share']
    print('Extra copies | Relative v2.1 | Relative v2.2 | Relative v2.3')
    for n in (0,1,3,8):
        owners = contest.owners_for(r['manifest'])
        replies = dict(r['receipts'])
        for i in range(n):
            k = f'peer_{i+5}'
            owners[k] = k
            replies[k] = replies['search']
        old,new,v23 = [pressure.score(tasks,truth,replies,owners,families=f)['board']['peer_4']['share']
                   for f in (False,True,"round-v4")]
        print(f'{n:12} | {old:13.4%} | {new:13.4%} | {v23:13.4%}')
        if not all(math.isclose(v,baseline,rel_tol=0,abs_tol=1e-12) for v in (new,v23)):
            raise ValueError('Guest allocation changed')

if __name__ == '__main__':
    compare(sys.argv[1])
