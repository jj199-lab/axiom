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
    server.last=r
class Handler(BaseHTTPRequestHandler):
    timeout=5
    def parse_request(self):
        if not super().parse_request():return False
        if self.headers.get_all('Host') not in (['127.0.0.1:8772'],['localhost:8772']):
            self.send_error(400,'Invalid Host')
            return False
        return True
    def send(self,data,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def send_round(self,r,history):
        # Keep the original JSON text for downloads. JS numbers lose nonce precision.
        data=dict(record=json.dumps(r,indent=2),history=history)
        self.send(json.dumps(data).encode(),'application/json')
    def do_GET(self):
        if self.path=='/': self.send((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/validator.html': self.send((ROOT/'validator.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path in ('/assets/axiom.svg','/assets/favicon.svg'):
            self.send((ROOT/self.path[1:]).read_bytes(),'image/svg+xml')
        elif self.path=='/comparison18':
            try:
                import policy_replay
                cases=policy_replay.compare()['scenarios']
                summary={k:{v:d['mean_guest_share'] for v,d in row.items()} for k,row in cases.items()}
                return self.send(json.dumps(summary).encode(),'application/json')
            except Exception:
                return self.send_error(422,'Comparison unavailable')
        elif self.path=='/archive15':
            try:
                import archive760
                evidence=archive760.audit()
            except Exception:
                return self.send_error(422,'Archive verification unavailable')
            self.send(json.dumps(evidence).encode(),'application/json')
        elif self.path in ('/pressure','/pressure-saved'):
            import contest
            try:
                if self.path=='/pressure-saved':
                    files=list(ROOT.glob('pressure-*.report.json'))+list(ROOT.glob('cycles/*/*.report.json'))
                    paths=sorted(files,key=lambda p:p.stat().st_mtime,reverse=True)
                    data=next(r for r in map(contest.file_json,paths) if r['manifest']['network'] is not None)
                else:data=self.server.pressure
                contest.verify(data)
                self.send(json.dumps(data,indent=2).encode(),'application/json')
            except StopIteration:self.send_error(404)
            except Exception:self.send_error(422)
        elif self.path in ('/field','/saved','/field.html','/saved.html'):
            from fieldlab import read
            from fieldreport import html
            try:
                if self.path.startswith('/saved'):
                    paths=sorted(ROOT.glob('field-*.json'),key=lambda p:p.stat().st_mtime,reverse=True)
                    data=next(r for r in map(read,paths) if r['network'] is not None)
                else:data=self.server.field
                if self.path.endswith('.html'):
                    self.send(html(data).encode(),'text/html; charset=utf-8')
                else:self.send(json.dumps(data,indent=2).encode(),'application/json')
            except StopIteration:self.send_error(404)
            except Exception:self.send_error(422)
        elif self.path=='/registered-evidence':
            from operator760 import bundle
            try:
                data=bundle(ROOT/'evidence/registered/pressure-1ecb631f04eb7c4b.report.json')
                self.send(json.dumps(data,indent=2).encode(),'application/json')
            except Exception:self.send_error(422)
        elif self.path=='/cycles':
            rows=[]
            for path in sorted(ROOT.glob('cycles/*/cycle.json'),reverse=True)[:10]:
                try:
                    item=json.loads(path.read_text())
                    rows.append({k:item.get(k) for k in ('utc','mode','status','cpu_seconds','wall_seconds','submitted')})
                except (OSError,ValueError):continue
            self.send(json.dumps(rows).encode(),'application/json')
        elif self.path=='/snapshot':
            self.send((ROOT/'subnet760-snapshot.json').read_bytes(),'application/json')
        elif self.path=='/experiment':
            from experiment import report
            self.send(json.dumps(report(),indent=2,allow_nan=False).encode(),'application/json')
        elif self.path=='/trial':
            from subnet760 import validate
            files=list(ROOT.glob('trial-*.json'))
            if not files:return self.send_error(404)
            try:
                trial=json.loads(max(files,key=lambda p:p.stat().st_mtime).read_text())
                validate(trial)
            except Exception:return self.send_error(422)
            self.send_round(trial,[])
        elif self.path=='/round': self.send_round(self.server.last,self.server.history)
        else: self.send_error(404)
    def do_POST(self):
        if self.path not in ('/network19','/health18','/round','/testnet','/status','/field','/live','/pressure') or self.headers.get('X-Axiom')!='local': return self.send_error(403)
        try:
            if self.path=='/network19':
                import monitor760
                state,_=monitor760.observe()
                return self.send(json.dumps(state).encode(),'application/json')
            if self.path=='/health18':
                import watch760
                return self.send(json.dumps(watch760.check()).encode(),'application/json')
            if self.path=='/pressure':
                import contest
                self.server.pressure=contest.run(self.server.ports)
                return self.do_GET()
            if self.path=='/field':
                self.server.field=field_round(self.server.ports)
                return self.do_GET()
            if self.path=='/live':
                import asyncio
                return self.send(json.dumps(asyncio.run(asyncio.wait_for(live(),45))).encode(),'application/json')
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
        self.send_round(self.server.last,self.server.history)
def field_round(ports):
    import fieldlab
    r=fieldlab.run(ports)
    fieldlab.verify(r)
    return r

async def live():
    import bittensor as bt
    async with bt.Client(network='test') as c:
        h=await c.finalized_block()
        v=await c.at(h)
        g=await v.read('metagraph',netuid=760)
        if g['network_registered_at']!=8718812 or g['name']!='AXIOM':raise ValueError('Wrong subnet')
        return dict(block=h,weights=await v.read('weights',netuid=760))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--guest-port',type=int)
    opts=parser.parse_args()
    if opts.guest_port is not None and not 1024<=opts.guest_port<=65535: parser.error('Invalid guest port')
    with services() as ports, HTTPServer(('127.0.0.1',8772),Handler) as server:
        if opts.guest_port:
            import asyncio,wire,proof
            info=asyncio.run(wire.request(opts.guest_port,'identity',{}))
            ports['peer_0']=proof.Endpoint(opts.guest_port,info['key'])
        import contest
        server.ports=ports
        server.pressure=contest.run(ports)
        server.field=field_round(ports)
        server.history=json.loads(HISTORY.read_text()) if HISTORY.exists() else []
        record(server)
        print('AXIOM 2.4 | http://127.0.0.1:8772 | Ctrl+C to stop',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
