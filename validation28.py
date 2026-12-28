"""CPU and wall times for local pressure trials and isolated registered scoring."""
import json, math, platform, statistics, time, resource
from pathlib import Path
import pressure, contest, lab, pilot, fieldlab, experiment

def cpu():
    return time.process_time()+sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])

def stats(samples):
    return dict(median=statistics.median(samples),p95=sorted(samples)[math.ceil(.95*len(samples))-1],raw=samples)

def trial():
    with lab.services() as ports:
        r=contest.run(ports)
    if len(r['receipts'])!=3 or not all(r['receipts'].values()):
        raise RuntimeError('Missing reply')
    return len(json.dumps(r,separators=(',',':')).encode())

def score_fn(n):
    tasks,truth=pressure.generate('axiom-cost','axiom-holdout')
    replies={str(i):dict(answers=[pressure.solve(t,('search','relative','basic','constant')[i%4]) for t in tasks]) for i in range(n)}
    owners={name:name for name in replies}
    def run():
        r=pressure.score(tasks,truth,replies,owners,families='round-v4')
        if not math.isclose(sum(m['share'] for m in r['board'].values())+r['unallocated'],1):
            raise ValueError('Share conservation failed')
    return run

def bench(fn,n=20):
    fn()
    walls,cpus,sizes=[],[],[]
    for _ in range(n):
        t=time.perf_counter()
        c=cpu()
        size=fn()
        cpus.append(cpu()-c)
        walls.append(time.perf_counter()-t)
        if size:sizes.append(size)
    return dict(wall_seconds=stats(walls),cpu_seconds=stats(cpus),json_bytes=stats(sizes) if sizes else None)

def fields():
    responses={k:dict(answers=fieldlab.answers(fieldlab.public(),k)) for k in ['search','basic','constant']}
    return fieldlab.results(responses)['yachts']

def main():
    result=dict(python=platform.python_version(),platform=platform.system(),pipeline=pilot.evaluate(experiment.measurements()),yachts=fields(),cold_local=bench(trial),score_only={str(n):bench(score_fn(n)) for n in (4,8,12,24,48)})
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':
    main()
