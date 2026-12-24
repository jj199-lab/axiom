"""Offline audit of the registered December 23 cycle."""
from pathlib import Path
import json
import contest
from contest import require, file_json
from operator760 import bundle

ROOT=Path(__file__).resolve().parent/'evidence/cycle14'
PIN='f420b933d73efd33e3f884a8b096ddb96c2091db9f800d54ef8b4c6bc9cdefb8'

def audit(folder=ROOT):
    report=PIN[:16]+'.report.json'
    r=bundle(folder/report,PIN)
    c,s,p=[file_json(folder/(name+'.json')) for name in ('cycle','snapshot','plan')]
    n=r['manifest']['network']
    board=r['results']['board']
    require(c['commit']==PIN and c['report']==report and c['plan']==p and c['board']==board,'Cycle mismatch')
    require(c['mode']=='registered' and c['status']=='complete' and c['submitted'] is False and
            c['publication']==[] and c['historical_check'] is True,'Unexpected run status')
    require(n['target']==s['block'] and s['block_hash']==r['target_hash'] and s['netuid']==760 and s['network']=='test','Snapshot mismatch')
    peers={v['uid']:v for v in s['peers']}
    require(len(peers)==len(s['peers'])==len(n['uids']) and c['external_coldkeys']==0,'Roster mismatch')
    for role,i in n['uids'].items():
        v=peers[i]
        require(v['active'] and v['owner_controlled'] and v['hotkey']==n['addresses'][role],'Peer mismatch')
    require(peers[n['uids']['validator']]['permit'],'Missing permit')
    vector=sorted((n['uids'][contest.role(k)],v['share']) for k,v in board.items() if v['share']>0)
    require(p==dict(commit=PIN,netuid=760,network='test',block=s['block'],version=0,
                    uids=[i for i,w in vector],weights=[w for i,w in vector]),'Allocation mismatch')
    require(c['preview']['argv']==['btcli','tx','set-weights','--network','test','--netuid','760','-w','axiom','-H','validator','--uids','1','--weights','1.0','--version-key','0','--dry-run'],'Preview mismatch')
    return dict(commit=PIN,block=s['block'],board=board,external=c['external_coldkeys'],seconds=c['wall_seconds'])

if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
