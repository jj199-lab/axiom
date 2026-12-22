from http.server import BaseHTTPRequestHandler,HTTPServer
from lab import ROOT,services,run,json
from datetime import datetime,timezone
import argparse
HISTORY=ROOT/'history.json'
def record(server,block=None):
    r=run(server.ports,block=block,history=server.history)
    item=dict(time=datetime.now(timezone.utc).isoformat(timespec='seconds'),seed=r['seed'],height=r['height'],
              scores={m['name']:m['score'] for m in r['miners']})
    history=(server.history+[item])[-30:]
    tmp=HISTORY.with_suffix('.tmp')
    tmp.write_text(json.dumps(history))
    tmp.replace(HISTORY)
    server.history=history
    server.last=dict(r,history=history)
class Handler(BaseHTTPRequestHandler):
    def send(self,data,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path=='/': self.send((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/round': self.send(json.dumps(self.server.last).encode(),'application/json')
        else: self.send_error(404)
    def do_POST(self):
        if self.path not in ('/round','/testnet','/status') or self.headers.get('X-Axiom')!='local': return self.send_error(403)
        try:
            if self.path=='/status':
                from status import fetch
                return self.send(json.dumps(fetch()).encode(),'application/json')
            block=None
            if self.path=='/testnet':
                from network_round import seed
                block=seed
            record(self.server,block)
        except Exception as exc:
            self.log_error('%s',exc)
            return self.send_error(503)
        self.send(json.dumps(self.server.last).encode(),'application/json')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--guest-port',type=int)
    opts=parser.parse_args()
    if opts.guest_port is not None and not 1024<=opts.guest_port<=65535: parser.error('Invalid guest port')
    with services() as ports, HTTPServer(('127.0.0.1',8769),Handler) as server:
        if opts.guest_port: ports['guest']=opts.guest_port
        server.ports=ports
        server.history=json.loads(HISTORY.read_text()) if HISTORY.exists() else []
        record(server)
        print('AXIOM 0.5 | http://127.0.0.1:8769 | Ctrl+C to stop',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
