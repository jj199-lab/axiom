"""Local registered-hotkey trial. No chain writes or external listeners."""
import argparse,json,subprocess,sys,hashlib,asyncio
from pathlib import Path
from contextlib import contextmanager
from bittensor.wallet import Wallet
from bittensor.wallets import verify_message,sign_message_key
from lab import run,ROOT
from proof import Endpoint

ROLES=['validator','formula','basic','constant']
NAMES=dict(zip(ROLES,['validator','search','basic','constant']))
def need(ok,why):
    if not ok: raise ValueError(why)
def message(kind,data):
    return 'AXIOM/test/760/v9/'+kind+'/'+hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def check(kind,data,proof,address):
    need(proof['ss58']==address and verify_message(message(kind,data),proof['signature'],address,crypto_type=1),'Invalid '+kind+' signature')
def graph():
    return json.loads(subprocess.check_output(['btcli','query','metagraph','--netuid','760','--network','test','--json'],timeout=60))
import re,secrets
from wire import digest,request
import bittensor as bt

def roster(g,addresses):
    need(g['netuid']==760 and g['name']=='AXIOM' and g['network_registered_at']==8718812,'Wrong subnet')
    need(set(ROLES)<=set(addresses) and len(set(addresses.values()))==len(addresses),'Duplicate or missing roles')
    need(g['owner_hotkey']==addresses['validator'],'Owner mismatch')
    ids={r:g['hotkeys'].index(addr) for r,addr in addresses.items()}
    need(g['validator_permit'][ids['validator']],'Validator permit missing')
    # Chain activity is based on last update. Verify participation through signed replies.
    need(len(g['active'])==len(g['hotkeys'])==len(g['coldkeys'])==len(g['validator_permit']),'Incomplete metagraph')
    need(all(g['coldkeys'][ids[r]]==g['owner_coldkey'] for r in ROLES),'Unexpected reference owner')
    return ids

def binding(pub,n):
    return [760,pub,n['addresses']['validator'],n['nonce'],n['block'],n['target']]

def authenticated(endpoint,validator):
    import time
    def envelope(path,data):
        request=dict(pub=endpoint.key,path=path,expires=int(time.time())+20,
                     token=secrets.token_hex(16),data=data)
        return dict(request=request,proof=sign_message_key(message('request-v2',request),validator))
    endpoint.envelope=envelope

def request_guard(validator):
    import time
    used={}
    def authorize(pub,path,body):
        req=body['request']
        now=int(time.time())
        need(req['pub']==pub and req['path']==path and now<=req['expires']<=now+30,'Expired request')
        check('request-v2',req,body['proof'],validator)
        for token in list(used):
            if used[token]<now:del used[token]
        need(req['token'] not in used and len(used)<256,'Duplicate or excess request')
        used[req['token']]=req['expires']
        return req['data']
    return authorize

def trial_worker(role,wallet,hotkey,port,validator=None,policy=None):
    from miner import serve
    key=Wallet(name=wallet,hotkey=hotkey or role).hotkey
    need(validator,'Pin the testnet validator or launch through join760.py')
    authorize=request_guard(validator)
    def bind(pub,data):
        nonce,start,end=data
        need(re.fullmatch('[a-f0-9]{64}',nonce) and type(start) is int and end==start+10,'Invalid binding')
        return sign_message_key(message('session-v2',[760,pub,validator,nonce,start,end]),key)
    serve(policy or NAMES[role],port,lambda pub:dict(key=pub,att=sign_message_key(message('session',[760,pub]),key)),
          authorize=authorize,bind=bind)

@contextmanager
def workers(addresses,peers=(),g=None,session=None):
    validator=Wallet(name='axiom',hotkey='validator').hotkey
    need(validator.ss58_address==addresses['validator'],'Wrong validator key')
    children=[]
    ports,proofs={},{}
    def join(port,role):
        info=asyncio.run(request(port,'identity',{}))
        need(info,'Missing session identity')
        pub,att=info['key'],info['att']
        if role is None:
            addr=att['ss58']
            need(addr not in addresses.values(),'Duplicate peer')
            role='peer_'+str(g['hotkeys'].index(addr))
        else:addr=addresses[role]
        check('session',[760,pub],att,addr)
        need(re.fullmatch('[0-9a-f]{64}',pub) and all(p.key!=pub for p in ports.values()),'Invalid or duplicate key')
        endpoint=Endpoint(port,pub)
        authenticated(endpoint,validator)
        if session is not None:
            att=asyncio.run(request(endpoint,'bind',[session['nonce'],session['block'],session['target']]))
            need(att,'No fresh attestation')
            check('session-v2',binding(pub,session),att,addr)
        addresses[role]=addr
        proofs[role]=att
        ports[NAMES.get(role,role)]=endpoint
    try:
        for role in ROLES[1:]:
            p=subprocess.Popen([sys.executable,str(ROOT/'subnet760.py'),'--serve-role',role,'--validator-address',addresses['validator']],stdout=subprocess.PIPE,text=True)
            children.append(p)
            join(int(p.stdout.readline().split()[0]),role)
        for port in peers:
            try:join(port,None)
            except (ValueError,KeyError,TypeError,AttributeError) as e:
                print('Skipping peer on port',port,'-',e,file=sys.stderr)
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
    a=n['anchor']
    h=a['block']
    need(type(h)==int and h>=8718812 and a['target']==h+2 and h==n['block'],'Invalid chronology')
    need(all(type(v)==str and re.fullmatch('0x[a-f0-9]{64}',v) for v in (a['hash'],r['height'])) and a['hash']!=r['height'],'Invalid hashes')
    secret=n['secret']
    need(type(secret)==str and re.fullmatch('[a-f0-9]{64}',secret) and hashlib.sha256(secret.encode()).hexdigest()==a['secret_hash'],'Secret does not match commitment')
    need((r['seed'],r['nonce'])==derive(a,secret),'Wrong randomness')
    ids=n['uids']
    roles=ROLES+[m['name'] for m in r['miners'][3:]]
    need(n['netuid']==760 and set(ids)==set(n['addresses'])==set(roles) and set(n['sessions'])==set(roles[1:]),'Invalid roles')
    need(len(set(ids.values()))==len(set(n['addresses'].values()))==len(roles) and all(type(u)==int and 0<=u<256 for u in ids.values()),'Invalid UID or address')
    for role,m in zip(roles[1:],r['miners']):
        if role.startswith('peer_'):need(role=='peer_'+str(ids[role]),'Wrong peer UID')
        check('session',[760,m['key']],n['sessions'][role],n['addresses'][role])

def derive(a,secret):
    # The block hash is public, so the validator secret keeps tasks unpredictable to miners.
    return digest(['seed',a['hash'],secret]),int(digest(['nonce',a['hash'],secret])[:32],16)

async def snapshot(height=None):
    async with bt.Client(network='test') as c:
        tip=await c.finalized_block()
        h=height if height is not None else tip
        need(h<=tip,'Block is not finalized')
        view=await c.at(h)
        g=await view.read('metagraph',netuid=760)
        need(g['block']==h,'Unpinned metagraph')
        return g,(await view.read('block_info',block=h))['hash']

async def target_hash(target,wait=False):
    async with bt.Client(network='test') as c:
        tip=await c.finalized_block()
        if wait:
            need(tip<target,'Target already finalized. Restart trial.')
            while tip<target:
                await asyncio.sleep(2)
                tip=await c.finalized_block()
        need(tip>=target,'Unfinalized target')
        return (await c.read('block_info',block=target))['hash']

async def verify_chain(r):
    validate(r)
    n=r['network']
    g,b=await snapshot(n['block'])
    need(b==n['anchor']['hash'] and roster(g,n['addresses'])==n['uids'],'Historical roster or anchor mismatch')
    need(await target_hash(n['anchor']['target'])==r['height'],'Target mismatch')

def preview(r,g):
    validate(r)
    n=r['network']
    ids=roster(g,n['addresses'])
    need(ids==n['uids'],'UID changed')
    need(g['commit_reveal_weights_enabled'],'Commit-reveal disabled')
    need(set(ids.values())==set(range(len(g['hotkeys']))),'Include all registered peers before preview')
    weights={str(ids[role]):m['weight'] for role,m in zip(ROLES[1:]+[m['name'] for m in r['miners'][3:]],r['miners']) if m['weight']>0}
    need(len(weights)>=max(1,g['min_allowed_weights']),'Insufficient positive scores')
    return ['btcli','tx','set-weights','--network','test','--netuid','760','-w','axiom','-H','validator','--uids',','.join(weights),'--weights',','.join(map(str,weights.values())),'--version-key',str(int(g['weights_version'])),'--dry-run']
def dry_run(r):
    asyncio.run(verify_chain(r))
    command=preview(r,graph())
    print('Dry run only',command,flush=True)
    subprocess.run(command,check=True,timeout=100)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--validator-address')
    ap.add_argument('--pressure-policy',choices=['search','relative'])
    ap.add_argument('--serve-role',choices=ROLES[1:])
    ap.add_argument('--wallet',default='axiom')
    ap.add_argument('--hotkey')
    ap.add_argument('--port',type=int,default=0)
    ap.add_argument('--peer-port',type=int,action='append',default=[])
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--preview-file',type=Path)
    ap.add_argument('--verify',type=Path)
    ap.add_argument('--verify-chain',type=Path)
    a=ap.parse_args()
    if a.preview_file:
        from verify_round import check as read_report
        return dry_run(read_report(a.preview_file))
    if a.serve_role:return trial_worker(a.serve_role,a.wallet,a.hotkey,a.port,a.validator_address,a.pressure_policy)
    if a.verify or a.verify_chain:
        from verify_round import check as read_report
        r=read_report(a.verify_chain or a.verify)
        validate(r)
        if a.verify_chain:
            asyncio.run(verify_chain(r))
            print('Historical testnet roster, permit and finalized hashes confirmed')
        return
    need(len(a.peer_port)<=9 and all(1024<=v<=65535 for v in a.peer_port),'Invalid peer ports')
    addresses={role:Wallet(name='axiom',hotkey=role).hotkey.ss58_address for role in ROLES}
    g=graph()
    print('AXIOM testnet 760 | block',g['block'],'| reference UIDs',roster(g,addresses),flush=True)
    if a.check:return
    with workers(addresses,a.peer_port,g) as (ports,proofs):
        g,b=asyncio.run(snapshot())
        ids=roster(g,addresses)
        secret=secrets.token_hex(32)
        anchor=dict(block=g['block'],hash=b,target=g['block']+2,secret_hash=hashlib.sha256(secret.encode()).hexdigest())
        print('Secret commitment (publish this now)',anchor['secret_hash'],flush=True)
        seed,nonce=derive(anchor,secret)
        async def wait():
            return await asyncio.wait_for(target_hash(anchor['target'],True),120)
        r=run(ports,block=lambda:asyncio.run(wait()),trial=True,anchor=anchor,seed=seed,nonce=nonce)
    r['network']=dict(secret=secret,anchor=anchor,sessions=proofs,addresses=addresses,uids=ids,block=g['block'],netuid=760)
    r['validator_signature']=sign_message_key(message('round',r),Wallet(name='axiom',hotkey='validator').hotkey)
    validate(r)
    path=ROOT/('trial-'+str(g['block'])+'-'+r['commit'][:8]+'.json')
    path.write_text(json.dumps(r,indent=2))
    for m in r['miners']:print(m['name'],m['points'],'/ 192',round(m['weight']*100,2),'%')
    print('Signed trial saved',path.name,flush=True)
    if a.preview:dry_run(r)
if __name__=='__main__':main()
