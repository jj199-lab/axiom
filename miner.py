from proof import payload
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
"""Three reference policies. Only public examples reach the HTTP handler."""
import json,itertools,sys
from http.server import BaseHTTPRequestHandler,HTTPServer
from mathcore import calculate,F

def candidates():
    for a,b,c in itertools.permutations('abc'):
        for op in ['*','/','+','-']:
            for op2 in ['*','/','+','-']:
                yield [a,b,op,c,op2]
                yield [a,b,c,op,op2]
                yield [a,b,op,a,c,op2,'/']
                yield [a,b,op,'100',c,op2,'/']
    yield ['a','b','*','c','*','3600','/']
    yield ['a','b','*','100','/','c','+']
    yield ['a','b','-','a','/','100','*','c','*']

def infer(task,policy):
    samples=task['examples']
    if policy=='constant':
        y=F(samples[0]['y'])
        return [str(y.numerator),str(y.denominator),'/']
    for expr in candidates():
        if policy=='basic' and len(expr)>5: continue
        try:
            if all(calculate(expr,s['x'])==F(s['y']) for s in samples):
                return expr
        except ZeroDivisionError:
            continue
    return []

class Miner(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        if self.path!='/solve': return self.send_error(404)
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<=32768: return self.send_error(400)
        tasks=json.loads(self.rfile.read(n))
        answers=[infer(t,self.server.policy) for t in tasks]
        signature=self.server.key.sign(payload(self.headers['X-Challenge'],tasks,answers))
        data=json.dumps([answers,signature.hex()]).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(data)

if __name__=='__main__':
    with HTTPServer(('127.0.0.1',0),Miner) as service:
        service.policy=sys.argv[1]
        service.key=Ed25519PrivateKey.generate()
        print(service.server_port,service.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),flush=True)
        service.serve_forever()
