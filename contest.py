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

OWNER_RULES=dict(RULES,allocation='best-per-coldkey-v1')

def ownership(g,ids):
    mapping={k:g['coldkeys'][uid] for k,uid in ids.items() if k!='validator'}
    require(all(type(v) is str and v.strip() for v in mapping.values()),'Missing coldkey')
    return {k:min(ids[x] for x in mapping if mapping[x]==owner) for k,owner in mapping.items()}

def check_owners(n,g):
    if 'owners' in n:
        require(ownership(g,n['uids'])==n['owners'],'Coldkey grouping changed')

def owners_for(m):
    if m['rules']==RULES:return None
    return {k:m['network']['owners'][role(k)] for k in m['keys']}

def validate_manifest(m):
    require(set(m)=={'network','keys','validator','rules','training_hash','secret_hash'},'Bad manifest')
    require(digest(m['rules']) in (digest(RULES),digest(OWNER_RULES)) and hex64(m['secret_hash']) and hex64(m['training_hash']),'Bad rules')
    keys=m['keys']
    require({'search','basic','constant'}<=set(keys) and len(keys)<=12,'Missing reference policies')
    require(all(k in ('search','basic','constant') or re.fullmatch('peer_[0-9]+',k) for k in keys),'Bad role')
    require(all(map(hex64,keys.values())) and len(set(keys.values()))==len(keys),'Bad keys')
    n=m['network']
    if m['rules']==OWNER_RULES:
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
    require(n['netuid']==760 and type(n['block'])==int and n['block']>=8718812 and n['target']==n['block']+3 and re.fullmatch('0x[a-f0-9]{64}',n['hash']),'Bad anchor')
    require(set(n['sessions'])==roles and set(n['addresses'])==set(ids)==roles|{'validator'},'Bad roster')
    require(m['validator']==n['addresses']['validator'] and len(ids)==len(set(n['addresses'].values())),'Bad owner')
    require(all(type(i)==int and 0<=i<256 for i in ids.values()) and len(set(ids.values()))==len(ids),'Bad UIDs')
    for k,pub in keys.items():
        r=role(k)
        if r.startswith('peer_'):require(r=='peer_'+str(ids[r]),'Peer mismatch')
        s.check('session',[760,pub],n['sessions'][r],n['addresses'][r])

def run(ports,network=None,validator=None,announce=None,holdout=None):
    secret=secrets.token_hex(32)
    tasks,_=generate(secret)
    if network is None:
        validator=Ed25519PrivateKey.generate()
        address=validator.public_key().public_bytes_raw().hex()
    else:address=network['addresses']['validator']
    m=dict(network=network,keys={k:v.key for k,v in ports.items()},validator=address,
           rules=OWNER_RULES if network and "owners" in network else RULES,training_hash=digest(tasks),secret_hash=digest([VERSION,secret]))
    validate_manifest(m)
    commit=digest(m)
    r=dict(manifest=m,commit=commit,precommit=sign(validator,'precommit',commit))
    if announce:announce('manifest',dict(r))
    def barrier(seals):
        r['seals']=seals
        r['barrier']=sign(validator,'sealed',[commit,seals])
        if announce:announce('sealed',dict(r))
    replies=asyncio.run(collect(ports,tasks,commit,on_sealed=barrier))
    receipts={v['name']:v['receipt'] for v in replies}
    target=holdout() if network else digest([VERSION,secret,'local'])
    _,truth=generate(secret,target)
    r.update(secret=secret,target_hash=target,receipts=receipts,
             results=score(tasks,truth,receipts,owners_for(m)))
    r['signature']=sign(validator,'report',digest(r))
    verify(r)
    return r

def verify(r,expected=None):
    require(set(r)=={'manifest','commit','precommit','seals','barrier','secret','target_hash','receipts','results','signature'},'Bad report schema')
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
    tasks,truth=generate(secret,target)
    require(digest(tasks)==m['training_hash'],'Training changed')
    require(set(r['receipts'])==set(r['seals'])==set(m['keys']),'Missing roster entry')
    for k,key in m['keys'].items():
        ch=commit+':'+k
        p,seal=r['receipts'][k],r['seals'][k]
        if seal is not None:check_seal(key,ch,tasks,seal)
        if p is not None:
            require(seal is not None,'Uncommitted reply')
            require(opening(key,ch,tasks,seal,[p['answers'],p['salt'],p['signature']])==p,'Bad reply')
    require(digest(score(tasks,truth,r['receipts'],owners_for(m)))==digest(r['results']),'Scores differ')
    return all(v is not None for v in r['receipts'].values())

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
    require(h==n['hash'] and complete_roster(g,n['addresses'])==n['uids'],'Historical roster mismatch')
    check_owners(n,g)
    require(asyncio.run(s.target_hash(n['target']))==r['target_hash'],'Target block mismatch')

    return external_owners(g,n['uids'],minimum)

def registered(peers,announce,minimum=0):
    import subnet760 as s
    require(len(peers)<=9 and all(1024<=p<=65535 for p in peers),'Invalid peer ports')
    addresses={k:s.Wallet(name='axiom',hotkey=k).hotkey.ss58_address for k in s.ROLES}
    validator=s.Wallet(name='axiom',hotkey='validator').hotkey
    with s.workers(addresses,peers,s.graph() if peers else None) as (ports,proofs):
        require(len(ports)==3+len(peers),'A requested peer failed to join')
        g,h=asyncio.run(s.snapshot())
        n=dict(netuid=760,block=g['block'],hash=h,target=g['block']+3,addresses=addresses,
               sessions=proofs,uids=complete_roster(g,addresses))
        n['owners']=ownership(g,n['uids'])
        external_owners(g,n['uids'],minimum)
        async def wait():
            return await asyncio.wait_for(s.target_hash(n['target'],True),150)
        return run(ports,n,validator,announce,lambda:asyncio.run(wait()))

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
        print('Historical registered roster, permit and both finalized hashes matched')
    print('Reproduced simulated pressure scores. No weight transaction.')
    print(json.dumps(report['results']['board'],indent=2))
    if not complete:raise SystemExit('Incomplete round. Diagnostic results only.')
