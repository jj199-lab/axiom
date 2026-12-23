"""Replay the public local demonstration and optionally compare its Git history."""
import argparse
import subprocess
from pathlib import Path
from operator760 import bundle
from contest import require

ROOT = Path(__file__).resolve().parent
PREFIX = 'evidence/public/5c2ccf736ca6608f.'
FIRST = 'f0e9f561d43b4175768203ee602935d3d381f21f'
SECOND = '96da4b0919b304b651ca14556dcc40a888586eb1'
DIGEST = '5c2ccf736ca6608f290965cf7b61cc07fcf89eec5233a7631c696f38812d7f21'

def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args],cwd=ROOT)

def history():
    require(git('rev-parse',SECOND+'^').decode().strip()==FIRST,'Unexpected parent')
    git('merge-base','--is-ancestor',SECOND,'HEAD')
    for rev,stage in [(FIRST,'manifest'),(SECOND,'sealed'),('HEAD','report')]:
        name=PREFIX+stage+'.json'
        require(git('show',rev+':'+name)==(ROOT/name).read_bytes(),'Different '+stage)
        names=git('ls-tree','-r','--name-only',rev,'evidence/public').decode().splitlines()
        require(stage=='report' or PREFIX+'report.json' not in names,'Early report')
        require(stage!='manifest' or PREFIX+'sealed.json' not in names,'Early seals')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--history',action='store_true')
    args=parser.parse_args()
    r=bundle(ROOT/(PREFIX+'report.json'),DIGEST)
    print('Signed local replay verified',r['results']['board'])
    if args.history:
        history()
        print('Git stage order verified',FIRST,SECOND)
