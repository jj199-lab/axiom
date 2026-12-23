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
    spec=[tuple(d) for d in task['dimensions']]
    for expr in candidates(policy):
        if dimension(expr,spec)!='Pass': continue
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
