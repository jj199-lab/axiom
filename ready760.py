"""Read-only checks before a registered, publicly committed trial."""
import argparse
import asyncio
import shutil
import subprocess
import subnet760 as s
from contest import require
from publish760 import repository

REPO='jj199-lab/axiom'

def access(repo=REPO):
    require(shutil.which('gh'),'Install GitHub CLI first')
    repository(repo)
    result=subprocess.run(['gh','api','--hostname','github.com','repos/'+repo,'--jq','.permissions.push'],
                          capture_output=True,text=True,timeout=15)
    require(result.returncode==0 and result.stdout.strip()=='true',
            'Check gh auth status --hostname github.com and repository write permissions')

def roster(g):
    require(g['netuid']==760 and g['network_registered_at']==8718812 and g['name']=='AXIOM','Wrong subnet')
    uid=g['hotkeys'].index(g['owner_hotkey'])
    require(g['validator_permit'][uid],'Owner validator permit missing')
    registered=list(range(len(g['hotkeys'])))
    require(len(g['active'])==len(g['coldkeys'])==len(registered),'Incomplete metagraph')
    others=[i for i in registered if g['coldkeys'][i] and g['coldkeys'][i]!=g['owner_coldkey']]
    active=[i for i,v in enumerate(g['active']) if v]
    outside=[i for i in active if g['coldkeys'][i] and g['coldkeys'][i]!=g['owner_coldkey']]
    return dict(block=g['block'],validator_uid=uid,validator_permit=True,validator_active=g['active'][uid],
                registered_uids=registered,registered_external_uids=others,
                registered_external_coldkeys=len({g['coldkeys'][i] for i in others}),
                active_uids=active,external_uids=outside,
                external_coldkeys=len({g['coldkeys'][i] for i in outside}))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--github',action='store_true',help='Also check GitHub CLI access')
    args=parser.parse_args()
    g,_=asyncio.run(s.snapshot())
    state=roster(g)
    print(state)
    if not state['validator_active']:
        print('Validator inactive on chain. Permit present. Signed rehearsal and preview allowed. No reactivation performed.')
    if args.github:
        access()
        print('Public repository and push permission confirmed. Branch rules can still reject writes.')
    print('Read-only check complete. No publication or weight transaction.')
