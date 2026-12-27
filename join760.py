"""Reference miner launcher with explicit testnet checks."""
import argparse
import asyncio
import subnet760 as s
from contest import require
from watch760 import health

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--wallet',required=True)
    cli.add_argument('--hotkey',required=True)
    cli.add_argument('--port',type=int,default=8872)
    cli.add_argument('--policy',choices=['search','relative'],default='search')
    args=cli.parse_args()
    require(1024<=args.port<=65535,'Invalid port')
    g,_=asyncio.run(s.snapshot())
    state=health(g)
    require(state['permit'],'Owner permit missing')
    address=s.Wallet(name=args.wallet,hotkey=args.hotkey).hotkey.ss58_address
    require(address in g['hotkeys'],'Hotkey not registered on testnet 760. Coordinate first.')
    uid=g['hotkeys'].index(address)
    require(g['coldkeys'][uid] and g['coldkeys'][uid]!=g['owner_coldkey'],'Owner wallet cannot join as an external miner')
    print('Registered UID',uid,'at block',state['block'],'| validator',state['level'],flush=True)
    s.trial_worker('formula',args.wallet,args.hotkey,args.port,g['owner_hotkey'],args.policy)

if __name__=='__main__':main()
