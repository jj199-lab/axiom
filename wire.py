"""Two-phase signed responses, one experiment per session."""
import hashlib,json,re,secrets,asyncio
from proof import verify,payload

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def valid_answers(answers,count=8):
    if type(answers)!=list or len(answers)!=count:raise ValueError('Wrong answer count')
    for row in answers:
        if type(row)!=list or len(row)>25 or any(type(t)!=str or not re.fullmatch(r'[abc+*/-]|[0-9]{1,10}',t) for t in row):
            raise ValueError('Malformed expression')

def unique(pairs):
    if len(pairs)!=len(dict(pairs)):raise ValueError('Duplicate JSON field')
    return dict(pairs)

def decode(raw):
    if len(raw)>32768:raise ValueError('Too large')
    depth=0
    for v in raw:
        if v in (91,123):depth+=1
        if v in (93,125):depth-=1
        if not 0<=depth<=12:raise ValueError('Invalid depth')
    return json.loads(raw,object_pairs_hook=unique)

async def exchange(port,path,data):
    if hasattr(port,'envelope') and path!='identity':
        data=port.envelope(path,data)
    body=json.dumps(data,separators=(',',':')).encode()
    reader,writer=await asyncio.open_connection('127.0.0.1',int(port),limit=8192)
    try:
        writer.write((f'POST /{path} HTTP/1.0\r\nHost: localhost\r\nContent-Length: {len(body)}\r\nContent-Type: application/json\r\n\r\n').encode()+body)
        await writer.drain()
        head=await reader.readuntil(b'\r\n\r\n')
        if head.split()[1]!=b'200':raise ValueError('Request failed')
        fields=[int(x.split(b':',1)[1]) for x in head.splitlines() if x.lower().startswith(b'content-length:')]
        if len(fields)!=1 or not 0<fields[0]<=32768:raise ValueError('Invalid size')
        return decode(await reader.readexactly(fields[0]))
    finally:writer.close()

async def request(port,path,data,timeout=3):
    try:return await asyncio.wait_for(exchange(port,path,data),timeout)
    except (OSError,ValueError,TypeError,IndexError,EOFError,RecursionError,asyncio.LimitOverrunError):return None

def check_seal(key,challenge,tasks,seal):
    if type(seal)!=dict or set(seal)!={'hash','sig'} or not re.fullmatch('[a-f0-9]{64}',seal['hash']):raise ValueError('Bad seal')
    verify(key,challenge+'/commit',tasks,seal['hash'],seal['sig'])

def opening(key,challenge,tasks,seal,response):
    answers,salt,sig=response
    valid_answers(answers,23 if len(tasks)==23 else 8)
    if type(salt)!=str or len(salt)!=32 or digest([challenge,key,salt,answers])!=seal['hash']:raise ValueError('Commitment mismatch')
    verify(key,challenge,tasks,answers,sig)
    return dict(key=key,challenge=challenge,signature=sig,answers=answers,salt=salt,seal=seal)
