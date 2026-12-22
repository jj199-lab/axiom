"""Independent example solver: infer a product plus an offset from samples."""
from fractions import Fraction
from http.server import BaseHTTPRequestHandler,HTTPServer
from itertools import permutations
import json,sys
def model(task):
    for a,b,c in permutations('abc'):
        if all(e['x'][a]+e['x'][b]*e['x'][c]==Fraction(e['y']) for e in task['examples']):
            return [a,b,c,'*','+']
    return []
class Guest(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/solve': return self.send_error(404)
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<65536: return self.send_error(400)
        tasks=json.loads(self.rfile.read(n))
        results=json.dumps([model(t) for t in tasks]).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(results)
if __name__=='__main__':
    HTTPServer(('127.0.0.1',8871),Guest).serve_forever()
