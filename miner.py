from proof import payload
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
"""Three reference policies. Only public examples reach the HTTP handler."""
import json,itertools,sys
from http.server import BaseHTTPRequestHandler,HTTPServer
from mathcore import calculate,F

from generator import shapes
from dimensions import dimension
from legacy_miner import candidates as engineering_candidates

def candidates(policy):
    yield from shapes(constants=policy!='basic')
    if policy=='search':
        yield from engineering_candidates()
        yield 'a b - c - a / 100 *'.split()

def infer(task,policy):
    samples=task['examples']
    if policy=='constant':
        y=F(samples[0]['y'])
        return [str(y.numerator),str(y.denominator),'/'] if y>=0 and max(len(str(y.numerator)),len(str(y.denominator)))<=10 else []
    if F(task["tolerance"]):return regress(task,policy=="search")
    spec=[tuple(d) for d in task['dimensions']]
    for expr in candidates(policy):
        if dimension(expr,spec)!='Pass': continue
        try:
            if all(calculate(expr,s['x'])==F(s['y']) for s in samples):
                return expr
        except ZeroDivisionError:
            continue
    return []

from science import regress
from wire import digest,decode,valid_answers
import secrets,re

class Miner(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def setup(self):
        super().setup()
        self.connection.settimeout(3)
    def dispatch(self,body):
        s=self.server
        if self.path=='/identity':return s.identity
        if s.authorize:
            body=s.authorize(s.pub,self.path[1:],body)
            if self.path=='/bind':return s.bind(s.pub,body)
        challenge=body['challenge']
        if not re.fullmatch(r'[a-f0-9]{64}:[a-z0-9_-]{1,64}',challenge):raise ValueError()
        if self.path=='/reveal':
            return s.pending.pop(challenge)
        if self.path!='/commit' or challenge in s.pending:raise ValueError()
        tasks=body['tasks']
        if type(tasks)==list and len(tasks)==8 and isinstance(tasks[0],dict) and tasks[0].get('kind')=='pressure-1':
            from pressure import solve
            answers=[solve(t,s.pressure_policy) for t in tasks]
        elif type(tasks)==list and len(tasks)==23:
            from fieldlab import answers as field_answers
            answers=field_answers(tasks,s.policy)
        else:
            if type(tasks)!=list or len(tasks)!=8:raise ValueError()
            for t in tasks:
                if set(t)!=set(('examples','dimensions','tolerance')) or len(t['examples'])!=12:raise ValueError()
                if t['tolerance'] not in ('0','1/50'):raise ValueError()
                for e in t['examples']:
                    if set(e['x'])!=set('abc') or any(type(v)!=int or not 0<=v<=5000 for v in e['x'].values()):raise ValueError()
                    if not re.fullmatch(r'-?[0-9]{1,32}(/[0-9]{1,32})?',e['y']):raise ValueError()
            answers=[infer(t,s.policy) for t in tasks]
        valid_answers(answers,len(tasks))
        salt=secrets.token_hex(16)
        h=digest([challenge,s.pub,salt,answers])
        if len(s.pending)>=16:s.pending.pop(next(iter(s.pending)))
        s.pending[challenge]=[answers,salt,s.key.sign(payload(challenge,tasks,answers)).hex()]
        return dict(hash=h,sig=s.key.sign(payload(challenge+'/commit',tasks,h)).hex())
    def do_POST(self):
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=32768:raise ValueError()
            data=json.dumps(self.dispatch(decode(self.rfile.read(n)))).encode()
        except (TypeError,KeyError,AttributeError,ValueError,IndexError,ArithmeticError,OSError,RecursionError):
            return self.send_error(400)
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

def serve(policy,port=0,attest=None,*,authorize=None,bind=None):
    with HTTPServer(('127.0.0.1',port),Miner) as service:
        service.authorize,service.bind=authorize,bind
        service.policy='search' if policy=='relative' else policy
        service.pressure_policy=policy
        service.pending={}
        service.key=Ed25519PrivateKey.generate()
        service.pub=service.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
        service.identity=attest(service.pub) if attest else dict(key=service.pub)
        print(service.server_port,service.pub,flush=True)
        service.serve_forever()
if __name__=='__main__':serve(sys.argv[1])
