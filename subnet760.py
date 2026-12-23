"""Local registered-hotkey trial. No chain writes or external listeners."""
import argparse,json,subprocess,sys,secrets,hashlib,asyncio
from pathlib import Path
from contextlib import contextmanager
from bittensor.wallet import Wallet
from bittensor.wallets import verify_message,sign_message_key
from lab import run,ROOT,POLICIES
from proof import Endpoint,verify
from network_round import seed
ROLES=['validator','formula','basic','constant']
NAMES=dict(zip(ROLES,['validator','search','basic','constant']))
def need(ok,why):
    if not ok: raise ValueError(why)
def message(kind,data):
    return 'AXIOM/test/760/v7/'+kind+'/'+hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def check(kind,data,proof,address):
    need(proof['ss58']==address and verify_message(message(kind,data),proof['signature'],address,crypto_type=1),'Invalid '+kind+' signature')
def graph():
    return json.loads(subprocess.check_output(['btcli','query','metagraph','--netuid','760','--network','test','--json'],timeout=60))
def roster(g,addresses):
    need(g['netuid']==760 and g['name']=='AXIOM','Wrong subnet')
    need(set(addresses)==set(ROLES) and len(set(addresses.values()))==4,'Expected four distinct roles')
    need(g['owner_hotkey']==addresses['validator'],'Owner mismatch')
    ids={r:g['hotkeys'].index(addresses[r]) for r in ROLES}
    need(g['validator_permit'][ids['validator']],'Validator permit missing')
    need(all(g['active'][i] and g['coldkeys'][i]==g['owner_coldkey'] for i in ids.values()),'Inactive or mismatched owner')
    return ids
def trial_worker(role,challenge):
    from miner import Miner,HTTPServer,Ed25519PrivateKey,Encoding,PublicFormat
    key=Wallet(name='axiom',hotkey=role).hotkey
    with HTTPServer(('127.0.0.1',0),Miner) as svc:
        svc.policy=NAMES[role]
        svc.key=Ed25519PrivateKey.generate()
        pub=svc.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
        att=sign_message_key(message('session',[role,challenge,pub]),key)
        print(json.dumps([svc.server_port,pub,att]),flush=True)
        svc.serve_forever()
@contextmanager
def workers(challenge,addresses):
    children=[]
    ports,proofs={},{}
    try:
        for role in ROLES[1:]:
            p=subprocess.Popen([sys.executable,str(ROOT/'subnet760.py'),'--worker',role,challenge],stdout=subprocess.PIPE,text=True)
            children.append(p)
            port,pub,att=json.loads(p.stdout.readline())
            check('session',[role,challenge,pub],att,addresses[role])
            proofs[role]=att
            ports[NAMES[role]]=Endpoint(port,pub)
        yield ports,proofs
    finally:
        for p in children:
            p.terminate()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.kill();p.wait()
            p.stdout.close()
def validate(r):
    from audit import audit
    audit(r)
    n=r['network']
    check('round',{k:v for k,v in r.items() if k!='validator_signature'},r['validator_signature'],n['addresses']['validator'])
    need(n['netuid']==760 and set(n['uids'])==set(ROLES) and len(set(n['uids'].values()))==4,'Incorrect trial network')
    need(len(set(n['addresses'].values()))==4,'Duplicate address')
    tasks=[{k:v for k,v in t.items() if k not in ('audit','formula')} for t in r['tasks']]
    need([m['name'] for m in r['miners']]==POLICIES,'Missing miner')
    for role,m in zip(ROLES[1:],r['miners']):
        p=m['receipt']
        need(p and m['status']=='online','Missing reply')
        check('session',[role,n['challenge'],p['key']],n['sessions'][role],n['addresses'][role])
        verify(tasks=tasks,**p)
        need(p['answers']==[c['tokens'] for c in m['checks']],'Graded expression mismatch')
def preview(r,g):
    validate(r)
    n=r['network']
    ids=roster(g,n['addresses'])
    need(ids==n['uids'],'UID changed')
    need(g['commit_reveal_weights_enabled'],'Commit-reveal disabled')
    need(len(g['hotkeys'])==4,'Additional miners detected. Closed trial preview disabled.')
    weights={str(ids[role]):m['weight'] for role,m in zip(ROLES[1:],r['miners']) if m['weight']>0}
    need(len(weights)>=max(1,g['min_allowed_weights']),'Insufficient positive scores')
    return ['btcli','tx','set-weights','--network','test','--netuid','760','-w','axiom','-H','validator','--weights',json.dumps(weights,separators=(',',':')),'--version-key',str(int(g['weights_version'])),'--dry-run']
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--worker',nargs=2,help=argparse.SUPPRESS)
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--verify',type=Path)
    a=ap.parse_args()
    if a.worker:return trial_worker(*a.worker)
    if a.verify:
        r=json.loads(a.verify.read_text())
        validate(r)
        print('Session bindings, miner receipts and validator signature verified against embedded keys')
        return
    addresses={role:Wallet(name='axiom',hotkey=role).hotkey.ss58_address for role in ROLES}
    g=graph()
    ids=roster(g,addresses)
    print('AXIOM testnet 760 | block',g['block'],'| validator permit confirmed | UIDs',ids,flush=True)
    if a.check:return
    challenge=secrets.token_hex(32)
    with workers(challenge,addresses) as (ports,proofs):
        r=run(ports,block=seed,trial=True)
    r['network']=dict(challenge=challenge,sessions=proofs,addresses=addresses,uids=ids,block=g['block'],netuid=760)
    r['validator_signature']=sign_message_key(message('round',r),Wallet(name='axiom',hotkey='validator').hotkey)
    validate(r)
    path=ROOT/('trial-'+str(r['height'])+'-'+challenge[:8]+'.json')
    path.write_text(json.dumps(r,indent=2))
    for m in r['miners']:print(m['name'],m['points'],'/ 256',round(m['weight']*100,2),'%')
    print('Verified signed local round',path.name,flush=True)
    if a.preview:
        command=preview(r,graph())
        print('Dry run only',command,flush=True)
        subprocess.run(command,check=True,timeout=100)
if __name__=='__main__':main()
