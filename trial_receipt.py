"""Summarize a completed registered round for private review without publishing it."""
import argparse
import json
from pathlib import Path
import contest
from contest import require
from operator760 import bundle

def receipt(path,expected,uid):
    r=bundle(path,expected)
    n=r['manifest']['network']
    role=f'peer_{uid}'
    require(n and n['uids'].get(role)==uid,'Expected a registered guest UID')
    board=r['results']['board']
    require(role in board and r['receipts'][role],'Missing guest response')
    return dict(manifest=r['commit'],testnet=760,anchor=n['block'],target=n['target'],
                guest_uid=uid,guest_hotkey=n['addresses'][role],
                qualified=board[role]['qualified'],cases=len(r['results']['cases']),
                credit=board[role]['credit'],simulated_share=board[role]['share'],
                verification='offline signed replay')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('report',type=Path)
    parser.add_argument('--expect',required=True)
    parser.add_argument('--uid',required=True,type=int)
    args=parser.parse_args()
    print(json.dumps(receipt(args.report,args.expect,args.uid),indent=2,allow_nan=False))
