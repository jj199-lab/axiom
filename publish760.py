"""Explicit opt-in publication of pre-reveal records to a public GitHub repository."""
import base64
import json
import re
import subprocess
from urllib.error import HTTPError
from urllib.request import urlopen
from contest import require, validate_manifest, check
from wire import digest

def public(path):
    try:
        with urlopen('https://api.github.com/repos/'+path,timeout=8) as response:
            return json.loads(response.read(512000))
    except HTTPError as exc:
        if exc.code not in (403,429):
            raise
        result = subprocess.run(['gh','api','--hostname','github.com','repos/'+path],
                                stdout=subprocess.PIPE,check=True,timeout=15)
        obj = json.loads(result.stdout)
        obj['_authenticated_read'] = True
        return obj

def repository(repo):
    require(re.fullmatch(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+',repo) and repo.split('/')[1] not in ('.','..'),'Use owner/repo')
    info=public(repo)
    require(info['private'] is False and info['full_name'].lower()==repo.lower(),'Public repository required')

def send(repo,stage,data):
    require(stage in ('manifest','sealed'),'Never auto-publish reports')
    fields={'manifest','commit','precommit'}
    if stage=='sealed': fields.update(('seals','barrier'))
    require(set(data)==fields,'Unexpected fields')
    m=data['manifest']
    validate_manifest(m)
    pin=digest(m)
    require(m['network'] and data['commit']==pin,'Registered commitment required')
    check(m,'precommit',pin,data['precommit'])
    if stage=='sealed':
        check(m,'sealed',[pin,data['seals']],data['barrier'])
    repository(repo)
    name='commitments/'+pin+'.'+stage+'.json'
    path=repo+'/contents/'+name
    body=(json.dumps(data,sort_keys=True,allow_nan=False)+'\n').encode()
    payload=dict(message='AXIOM 760 '+stage+' '+pin[:16],content=base64.b64encode(body).decode())
    result=subprocess.run(['gh','api','--hostname','github.com','--method','PUT','repos/'+path,'--input','-'],
                          input=json.dumps(payload).encode(),stdout=subprocess.PIPE,check=True,timeout=20)
    sha=json.loads(result.stdout)['commit']['sha']
    require(re.fullmatch('[0-9a-f]{40}',sha),'Missing Git revision')
    obj=public(path+'?ref='+sha)
    require(obj['encoding']=='base64' and base64.b64decode(obj['content'])==body,'GitHub readback differs')
    receipt=dict(stage=stage,url='https://github.com/'+repo+'/blob/'+sha+'/'+name,digest=digest(data),readback=True)
    if obj.get('_authenticated_read'):
        receipt['authenticated_readback'] = True
    print('Published',receipt['url'],flush=True)
    return receipt
