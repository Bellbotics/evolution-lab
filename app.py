import argparse, json, mimetypes, secrets, threading, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import engine as e
import publish
from enterprise import lab, evolve

TOKEN=secrets.token_hex(24)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data,code=200,mime='application/json',download=None):
        if not isinstance(data,bytes): data=json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        if download: self.send_header('Content-Disposition','attachment; filename="'+download+'"')
        self.end_headers()
        try: self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError): pass
    def handle_request(self,post):
        if self.headers.get('Host')!=self.server.host: return self.send({},403)
        path=urlsplit(self.path)
        q=parse_qs(path.query); uid=q.get('id',[None])[0]
        if post:
            if self.headers.get('X-Lab')!=TOKEN or self.headers.get('Origin')!='http://'+self.server.host:
                return self.send({},403)
            n=int(self.headers.get('Content-Length',0))
            if path.path.startswith(('/api4/','/api6/')):
                if n<1 or n>48_000_000: raise ValueError('Limit the import to 32 MiB.')
                return self.send((evolve if path.path.startswith("/api6/") else lab).handle(path.path[6:],json.loads(self.rfile.read(n))))
            if n<0 or n>8_000_000: raise ValueError('Upload exceeds the 8 MB request limit')
            obj=json.loads(self.rfile.read(n))
            if path.path=='/project': return self.send(dict(task=e.save_project(obj)))
            if path.path=='/pr': return self.send(publish.publish(uid,obj))
            if path.path=='/start': return self.send(dict(id=e.launch(obj)))
            if path.path=='/resume': return self.send(dict(id=e.launch({},uid)))
            if path.path=='/pause' and uid and uid==e.ACTIVE:
                e.STOP.set(); return self.send({})
        elif path.path=='/evolve':
            return self.send((e.ROOT/'web'/'evolve.html').read_bytes().replace(b'LAB_TOKEN',TOKEN.encode()),200,'text/html')
        elif path.path=='/enterprise':
            return self.send((e.ROOT/'web'/'api.html').read_bytes().replace(b'LAB_TOKEN',TOKEN.encode()),200,'text/html')
        elif path.path in ['/','/evolve.css','/evolve.js','/api.css','/api.js','/example.json','/records.json','/style.css','/ui.js','/studio.js']:
            p=e.ROOT/'web'/(path.path[1:] or 'index.html')
            return self.send(p.read_bytes().replace(b'LAB_TOKEN',TOKEN.encode()),200,mimetypes.guess_type(p.name)[0])
        elif path.path=='/sample':
            return self.send({name:(e.ROOT/'examples'/name).read_text() for name in ['refunds.py','one_pass.py','cases.json']})
        elif path.path=='/state': return self.send(e.state(uid,max(0,int(q.get('offset',['0'])[0]))))
        elif path.path=='/health': return self.send(e.ready())
        elif path.path=='/patch':
            return self.send(e.review(uid).encode(),200,'text/plain','evolution-'+uid+'.patch')
        elif path.path=='/export':
            s=e.state(uid)
            if not s['run'] or uid!=s['run']['id']: raise ValueError('Unknown run')
            return self.send(dict(run=s['run'],trials=s['trials']),download='run-'+uid+'.json')
        return self.send({},404)
    def do_GET(self):
        try: self.handle_request(self.command=='POST')
        except Exception as err: self.send({'error':str(err)},400)
    do_POST=do_GET

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8787)
    p.add_argument('--no-browser',action='store_true')
    args=p.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    server.host='127.0.0.1:'+str(server.server_port)
    e.setup()
    url='http://'+server.host
    print('Evolution Lab  /  '+url+'  /  Ctrl+C to exit',flush=True)
    print('API workspace  /  '+url+'/enterprise',flush=True)
    if not args.no_browser: threading.Timer(.4,webbrowser.open,args=(url+"/enterprise",)).start()
    try: server.serve_forever()
    except KeyboardInterrupt:
        e.STOP.set(); print('Stopping. Resume interrupted trials from the dashboard.')
