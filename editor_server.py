from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json, re, base64, hashlib, shutil, datetime, subprocess, sys, webbrowser, os
ROOT=Path(__file__).resolve().parent
DIR=ROOT/'content/projects'
INDEX=DIR/'index.json'
os.chdir(ROOT)
def read():
    return [dict(json.loads((DIR/i/'project.json').read_text(encoding='utf-8')),id=i) for i in json.loads(INDEX.read_text())]
def write(items):
    if not isinstance(items,list): raise ValueError('Invalid project list')
    ids=[p['id'] for p in items]
    if len(set(ids))!=len(ids) or any(not re.fullmatch('[a-zA-Z0-9_-]+',i) for i in ids): raise ValueError('Invalid project IDs')
    backup=ROOT/'.portfolio-backups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');shutil.copytree(DIR,backup)
    def asset(value,folder,fmt=None):
        if not value or not value.startswith('data:'): return value
        head,raw=value.split(',',1); data=base64.b64decode(raw,validate=True)
        if len(data)>15000000: raise ValueError('Media exceeds 15 MB')
        ext=fmt or {'image/png':'png','image/jpeg':'jpg','image/webp':'webp','image/gif':'gif'}.get(head[5:].split(';')[0])
        if ext not in ('png','jpg','webp','gif','glb','gltf','stl','obj','3mf','step','stp','iges','igs'): raise ValueError('Unsupported media format')
        folder.mkdir(parents=True,exist_ok=True); dest=folder/(hashlib.sha256(data).hexdigest()[:24]+'.'+ext);dest.write_bytes(data);return dest.relative_to(ROOT).as_posix()
    for p in items:
        d=DIR/p['id'];d.mkdir(exist_ok=True);p['cover']=asset(p.get('cover',''),d/'photos')
        for b in p.get('blocks',[]):
            if b['type'] in ('photo','cad'): b['data']=asset(b.get('data',''),d/('cad' if b['type']=='cad' else 'photos'),b.get('format','glb') if b['type']=='cad' else None)
            for photo in b.get('photos',[]): photo['data']=asset(photo.get('data',''),d/'photos')
        tmp=d/'project.tmp';tmp.write_text(json.dumps({k:v for k,v in p.items() if k!='id'},indent=2,ensure_ascii=False),encoding='utf-8');tmp.replace(d/'project.json')
    INDEX.write_text(json.dumps(ids,indent=2),encoding='utf-8');subprocess.run([sys.executable,'build.py'],check=True)
    return {'projects':read(),'bytes':sum(f.stat().st_size for f in DIR.rglob('*') if f.is_file())}
class Handler(SimpleHTTPRequestHandler):
    def reply(self,obj,status=200):
        data=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/api/projects': return self.reply(read())
        if any(x.startswith('.') for x in self.path.split('/')): return self.send_error(403)
        super().do_GET()
    def do_POST(self):
        if self.path!='/api/projects' or self.headers.get('Origin')!='http://127.0.0.1:8765' or self.headers.get('Content-Type')!='application/json': return self.send_error(403)
        try:
            n=int(self.headers['Content-Length']);
            if n>200000000: raise ValueError('Request too large')
            self.reply(write(json.loads(self.rfile.read(n))))
        except Exception as e: self.reply({'error':str(e)},400)
if __name__=='__main__':
    subprocess.run([sys.executable,'build.py'],check=True);server=ThreadingHTTPServer(('127.0.0.1',8765),Handler);webbrowser.open('http://127.0.0.1:8765/Project-Editor.html');server.serve_forever()
