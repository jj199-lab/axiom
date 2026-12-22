import csv,sys
from lab import services,run
if __name__=='__main__':
    writer=csv.writer(sys.stdout)
    writer.writerow(['seed','miner','status','credits','weight','elapsed_ms'])
    with services() as ports:
        history=[]
        for seed in range(30):
            result=run(ports,seed,nonce=100+seed,history=history)
            history.append(dict(scores={m["name"]:m["score"] for m in result["miners"]}))
            for m in result['miners']:
                writer.writerow([seed,m['name'],m['status'],m['points'],m['weight'],m['ms']])
