"""Check a forwarded miner session without loading validator wallet files."""
import argparse
import asyncio
import subnet760 as s
from contest import require

def inspect_peer(info,g):
    addr=info['att']['ss58']
    s.check('session',[760,info['key']],info['att'],addr)
    require(g['netuid']==760 and g['name']=='AXIOM' and g['network_registered_at']==8718812,'Wrong subnet')
    require(addr in g['hotkeys'],'Unregistered miner')
    uid=g['hotkeys'].index(addr)
    require(len(g['coldkeys'])==len(g['hotkeys'])==len(g['active']),'Incomplete metagraph')
    require(g['coldkeys'][uid] and g['coldkeys'][uid]!=g['owner_coldkey'],'Owner-controlled miner')
    return dict(uid=uid,chain_active=g["active"][uid],hotkey=addr,block=g['block'])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('port',type=int)
    args=parser.parse_args()
    require(1024<=args.port<=65535,'Invalid port')
    info=asyncio.run(s.request(args.port,'identity',{}))
    require(info,'No session response')
    g,_=asyncio.run(s.snapshot())
    print('Preflight only. Fresh session proof required at round start.',inspect_peer(info,g))
