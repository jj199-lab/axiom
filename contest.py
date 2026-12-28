"""AXIOM 1.2 read-only pressure competition and evidence verifier."""
import argparse
import asyncio
import json
import re
import secrets
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lab import collect, services, ROOT
from pressure import RULES, VERSION, generate, score
from proof import verify as verify_signature, payload
from wire import digest, unique, check_seal, opening

def require(ok,why):
    if not ok:raise ValueError(why)

def hex64(v):
    return isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v)

def file_json(path):
    return json.loads(path.read_text(),object_pairs_hook=unique)

def role(name):
    return 'formula' if name=='search' else name

def sign(key,kind,data):
    if isinstance(key,Ed25519PrivateKey):
        return key.sign(payload(VERSION+'/'+kind,[],data)).hex()
    import subnet760 as s
    return s.sign_message_key(s.message(VERSION+'/'+kind,data),key)

def check(manifest,kind,data,signature):
    if manifest['network'] is None:
        verify_signature(manifest['validator'],VERSION+'/'+kind,[],data,signature)
    else:
        import subnet760 as s
        s.check(VERSION+'/'+kind,data,signature,manifest['validator'])

LEGACY_OWNER_RULES=dict(RULES,allocation='best-per-coldkey-v1')
V2_OWNER_RULES=dict(RULES,allocation='one-entry-per-owner-per-case-v2',training='future-block-v2')
V3_OWNER_RULES=dict(V2_OWNER_RULES,allocation='prediction-families-v3',family_ppm=1)
V4_OWNER_RULES=dict(V2_OWNER_RULES,allocation='round-v4',family_ppm=1,round_ppm=20,rounding_credit_margin=.005)
OWNER_RULES=dict(V4_OWNER_RULES,attribution='axiom-behavior-v1')
LOCAL_RULES=dict(RULES,allocation='local-responders-v2')

def current(m):
    return m['rules'] in (OWNER_RULES,V4_OWNER_RULES,V3_OWNER_RULES,V2_OWNER_RULES,LOCAL_RULES)

def training_seed(secret,block_hash):
    return digest(['AXIOM/760/training/v2',secret,block_hash])

def results(m,tasks,truth,receipts):
    out=score(tasks,truth,receipts,owners_for(m),per_case=current(m),families='round-v4' if m['rules'] in (OWNER_RULES,V4_OWNER_RULES) else m['rules']==V3_OWNER_RULES)
    if m['rules']==OWNER_RULES:
        from attribution24 import describe
        out['attribution']=describe(out,owners_for(m))
    if current(m):
        out['missing_replies']=sorted(k for k,p in receipts.items() if p is None)
        out['absent_uids']={str(uid):0.0 for uid in (m['network'] or {}).get('absent',[])}
    return out

def check_roster(g,n):
    if 'absent' not in n:
        return complete_roster(g,n['addresses'])
    import subnet760 as s
    ids=s.roster(g,n['addresses'])
    absent=sorted(set(range(len(g['hotkeys'])))-set(ids.values()))
    require(absent==n['absent'] and len(g['hotkeys'])==n['size'],'Roster changed')
    return ids

def ownership(g,ids):
    mapping={k:g['coldkeys'][uid] for k,uid in ids.items() if k!='validator'}
    require(all(type(v) is str and v.strip() for v in mapping.values()),'Missing coldkey')
    return {k:min(ids[x] for x in mapping if mapping[x]==owner) for k,owner in mapping.items()}

def check_owners(n,g):
    if 'owners' in n:
        require(ownership(g,n['uids'])==n['owners'],'Coldkey grouping changed')

def owners_for(m):
    if m['rules'] in (RULES,LOCAL_RULES):return None
    return {k:m['network']['owners'][role(k)] for k in m['keys']}

def validate_manifest(m):
    require(set(m)=={'network','keys','validator','rules','training_hash','secret_hash'},'Bad manifest')
    require(digest(m['rules']) in tuple(map(digest,(RULES,LEGACY_OWNER_RULES,OWNER_RULES,V4_OWNER_RULES,V3_OWNER_RULES,V2_OWNER_RULES,LOCAL_RULES))) and hex64(m['secret_hash']) and hex64(m['training_hash']),'Bad rules')
    keys=m['keys']
    require({'search','basic','constant'}<=set(keys) and len(keys)<=12,'Missing reference policies')
    require(all(k in ('search','basic','constant') or re.fullmatch('peer_[0-9]+',k) for k in keys),'Bad role')
    require(all(map(hex64,keys.values())) and len(set(keys.values()))==len(keys),'Bad keys')
    n=m['network']
    if m['rules']==LOCAL_RULES:require(n is None,'Local rules only')
    if n is not None:
        require(('absent' in n)==current(m),'Wrong roster version')
    if m['rules'] in (OWNER_RULES,V4_OWNER_RULES,V3_OWNER_RULES,V2_OWNER_RULES,LEGACY_OWNER_RULES):
        require(n and isinstance(n.get('owners'),dict),'Missing owner groups')
        groups=n['owners']
        require(set(groups)=={role(k) for k in keys},'Owner roster mismatch')
        for k,label in groups.items():
            require(type(label) is int and label==min(n['uids'][x] for x in groups if groups[x]==label),'Invalid owner group')
    else:
        require(n is None or 'owners' not in n,'Unexpected owner groups')
    if n is None:
        require(hex64(m['validator']),'Bad validator')
        return
    import subnet760 as s
    ids=n['uids']
    roles={role(k) for k in keys}
    require(n['netuid']==760 and type(n['block'])==int and n['block']>=8718812 and type(n['target']) is int and n['target']==n['block']+(10 if current(m) else 3) and re.fullmatch('0x[a-f0-9]{64}',n['hash']),'Bad anchor')
    require(set(n['sessions'])==roles and set(n['addresses'])==set(ids)==roles|{'validator'},'Bad roster')
    require(m['validator']==n['addresses']['validator'] and len(ids)==len(set(n['addresses'].values())),'Bad owner')
    require(all(type(i)==int and 0<=i<256 for i in ids.values()) and len(set(ids.values()))==len(ids),'Bad UIDs')
    if current(m):
        require(type(n['size']) is int and len(ids)<=n['size']<=256,'Invalid roster size')
        require(all(type(i) is int for i in n['absent']) and
                sorted(list(ids.values())+n['absent'])==list(range(n['size'])),'Invalid absent UIDs')
        require(hex64(n['nonce']) and type(n['training_block']) is int and n['training_block']==n['block']+5,'Invalid session')
        require(m['training_hash']==digest([m['secret_hash'],n['training_block']]),'Wrong training commitment')
    for k,pub in keys.items():
        r=role(k)
        if r.startswith('peer_'):require(r=='peer_'+str(ids[r]),'Peer mismatch')
        if current(m):
            s.check('session-v2',s.binding(pub,n),n['sessions'][r],n['addresses'][r])
        else:s.check('session',[760,pub],n['sessions'][r],n['addresses'][r])

def run(ports,network=None,validator=None,announce=None,holdout=None,training=None):
    secret=secrets.token_hex(32)
    tasks,_=generate(secret) if network is None else (None,None)
    if network is None:
        validator=Ed25519PrivateKey.generate()
        address=validator.public_key().public_bytes_raw().hex()
    else:address=network['addresses']['validator']
    m=dict(network=network,keys={k:v.key for k,v in ports.items()},validator=address,
           rules=OWNER_RULES if network else LOCAL_RULES,training_hash=digest(tasks),secret_hash=digest([VERSION,secret]))
    if network:m['training_hash']=digest([m['secret_hash'],network['training_block']])
    validate_manifest(m)
    commit=digest(m)
    r=dict(manifest=m,commit=commit,precommit=sign(validator,'precommit',commit))
    if announce:announce('manifest',dict(r))
    seed=secret
    if network:
        training_hash=training()
        seed=training_seed(secret,training_hash)
        tasks,_=generate(seed)
    def barrier(seals):
        r['seals']=seals
        r['barrier']=sign(validator,'sealed',[commit,seals])
        if announce:announce('sealed',dict(r))
    replies=asyncio.run(collect(ports,tasks,commit,on_sealed=barrier))
    receipts={v['name']:v['receipt'] for v in replies}
    target=holdout() if network else digest([VERSION,secret,'local'])
    if network:r['training_block_hash']=training_hash
    _,truth=generate(seed,target)
    r.update(secret=secret,target_hash=target,receipts=receipts,
             results=results(m,tasks,truth,receipts))
    r['signature']=sign(validator,'report',digest(r))
    verify(r)
    return r

def verify(r,expected=None):
    extra={'training_block_hash'} if r['manifest']['rules'] in (OWNER_RULES,V4_OWNER_RULES,V3_OWNER_RULES,V2_OWNER_RULES) else set()
    require(set(r)==extra|{'manifest','commit','precommit','seals','barrier','secret','target_hash','receipts','results','signature'},'Bad report schema')
    m=r['manifest']
    validate_manifest(m)
    commit=digest(m)
    require(r['commit']==commit and (expected is None or expected==commit),'Unexpected commitment')
    check(m,'precommit',commit,r['precommit'])
    check(m,'sealed',[commit,r['seals']],r['barrier'])
    check(m,'report',digest({k:v for k,v in r.items() if k!='signature'}),r['signature'])
    secret=r['secret']
    require(hex64(secret) and digest([VERSION,secret])==m['secret_hash'],'Secret mismatch')
    target=r['target_hash']
    if m['network'] is None:require(target==digest([VERSION,secret,'local']),'Local seed changed')
    else:require(re.fullmatch('0x[a-f0-9]{64}',target) and target!=m['network']['hash'],'Bad target')
    if extra:
        require(re.fullmatch('0x[a-f0-9]{64}',r['training_block_hash']),'Invalid training hash')
        secret=training_seed(secret,r['training_block_hash'])
    tasks,truth=generate(secret,target)
    if not extra:require(digest(tasks)==m['training_hash'],'Training changed')
    require(set(r['receipts'])==set(r['seals'])==set(m['keys']),'Missing roster entry')
    for k,key in m['keys'].items():
        ch=commit+':'+k
        p,seal=r['receipts'][k],r['seals'][k]
        if seal is not None:check_seal(key,ch,tasks,seal)
        if p is not None:
            require(seal is not None,'Uncommitted reply')
            require(opening(key,ch,tasks,seal,[p['answers'],p['salt'],p['signature']])==p,'Bad reply')
    require(digest(results(m,tasks,truth,r['receipts']))==digest(r['results']),'Scores differ')
    return current(m) or all(v is not None for v in r['receipts'].values())

def complete_roster(g,addresses):
    import subnet760 as s
    ids=s.roster(g,addresses)
    require(set(ids.values())==set(range(len(g['hotkeys']))),'Missing registered UID. Connect all registered peers.')
    return ids

def external_owners(g, ids, minimum):
    owners = {g['coldkeys'][uid] for role, uid in ids.items() if role.startswith('peer_')}
    owners.discard(g['owner_coldkey'])
    require(all(isinstance(k,str) and k.strip() for k in owners),'Missing peer owner')
    require(0 <= minimum <= len(owners),'Insufficient distinct non-owner coldkeys')
    return len(owners)

def verify_chain(r, minimum=0):
    import subnet760 as s
    verify(r)
    n=r['manifest']['network']
    require(n is not None,'Local round')
    g,h=asyncio.run(s.snapshot(n['block']))
    require(h==n['hash'] and check_roster(g,n)==n['uids'],'Historical roster mismatch')
    check_owners(n,g)
    require(asyncio.run(s.target_hash(n['target']))==r['target_hash'],'Target block mismatch')

    if current(r['manifest']):
        require(asyncio.run(s.target_hash(n['training_block']))==r['training_block_hash'],'Training block mismatch')
        responding={role(k):n['uids'][role(k)] for k,p in r['receipts'].items() if p}
        return external_owners(g,responding,minimum)
    return external_owners(g,n['uids'],minimum)

def registered(peers,announce,minimum=0):
    import subnet760 as s
    require(len(peers)<=9 and all(1024<=p<=65535 for p in peers),'Invalid peer ports')
    addresses={k:s.Wallet(name='axiom',hotkey=k).hotkey.ss58_address for k in s.ROLES}
    validator=s.Wallet(name='axiom',hotkey='validator').hotkey
    g,h=asyncio.run(s.snapshot())
    s.roster(g,addresses)
    n=dict(netuid=760,block=g['block'],hash=h,target=g['block']+10,addresses=addresses,
           training_block=g['block']+5,nonce=secrets.token_hex(32),size=len(g['hotkeys']))
    with s.workers(addresses,peers,g,session=n) as (ports,proofs):
        n.update(sessions=proofs,uids=s.roster(g,addresses))
        n['absent']=sorted(set(range(n['size']))-set(n['uids'].values()))
        n['owners']=ownership(g,n['uids'])
        external_owners(g,n['uids'],minimum)
        async def wait(field):
            return await asyncio.wait_for(s.target_hash(n[field],True),160)
        return run(ports,n,validator,announce,lambda:asyncio.run(wait('target')),
                   lambda:asyncio.run(wait('training_block')))

def save(stage,data):
    path=ROOT/f"pressure-{data['commit'][:16]}.{stage}.json"
    with path.open('x') as f:json.dump(data,f,indent=2)
    print(stage,path.name,data['commit'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--registered',action='store_true')
    group.add_argument('--verify',type=Path)
    group.add_argument('--verify-chain',type=Path)
    parser.add_argument('--expect')
    parser.add_argument('--peer-port',type=int,action='append',default=[])
    args=parser.parse_args()
    if args.verify or args.verify_chain:
        report=file_json(args.verify or args.verify_chain)
    else:
        if args.registered:report=registered(args.peer_port,save)
        else:
            with services() as ports:report=run(ports,announce=save)
        save('report',report)
    complete=verify(report,args.expect)
    if args.verify_chain or args.registered:
        verify_chain(report)
        print('Historical registered roster, permit and finalized hashes matched')
    else:print('Offline consistency only. Use --expect with an independent digest and --verify-chain for registered identity.')
    print('Reproduced simulated pressure scores. No weight transaction.')
    if current(report['manifest']):
        print('Absent UIDs',list(report['results']['absent_uids']))
        print('Missing replies',report['results']['missing_replies'])
    print(json.dumps(report['results']['board'],indent=2))
    if not complete:raise SystemExit('Incomplete round. Diagnostic results only.')
