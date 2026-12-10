"""Local IT operations demonstration; deterministic agents, not an LLM."""
import sqlite3, json, re
from contextlib import contextmanager
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone
from urllib.parse import urlsplit
DB=Path(__file__).with_name('operations.db')
def now(): return datetime.now(timezone.utc).isoformat()
@contextmanager
def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()
def init():
    with connect() as c:
        c.executescript('CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, title TEXT, description TEXT, category TEXT, priority TEXT, recommendation TEXT, status TEXT, created TEXT); CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, incident_id INTEGER, action TEXT, detail TEXT, created TEXT);')
def classify(text):
    for category,words in [('Security',['phishing','malware','breach']),('Identity & Access Management',['password reset','forgot password','account locked','mfa','password','access denied']),('Network',['network','vpn','dns']),('Application',['application','login','error']),('Database',['database','sql'])]:
        if any(re.search(r'\b'+w+r'\b',text.lower()) for w in words): return category
    return 'General'
def prioritize(text,category):
    return 'P1' if category=='Security' or any(w in text.lower() for w in ['all users','outage','critical']) else 'P2' if any(w in text.lower() for w in ['blocked','unavailable']) else 'P3'
def recommend(category):
    return {'Security':'Escalate to security team; preserve evidence.','Identity & Access Management':'Verify requester identity and follow the approved account recovery procedure.','Network':'Check service health and connectivity; route to network team.','Application':'Collect error details and check application health.','Database':'Review database availability and diagnostic logs.','General':'Gather impact details and route to service desk.'}[category]
def audit(c,i,a,d): c.execute('INSERT INTO audit(incident_id,action,detail,created) VALUES(?,?,?,?)',(i,a,d,now()))
def create(title,description):
    if not isinstance(title,str) or not isinstance(description,str) or not title.strip() or not description.strip() or len(title)>200 or len(description)>4000: raise ValueError('Provide a title and description within limits.')
    text=title+' '+description; category=classify(text); priority=prioritize(text,category); rec=recommend(category)
    with connect() as c:
        i=c.execute('INSERT INTO incidents(title,description,category,priority,recommendation,status,created) VALUES(?,?,?,?,?,?,?)',(title,description,category,priority,rec,'Pending review',now())).lastrowid
        for a,d in [('Created',title),('Classification agent',category),('Priority agent',priority),('Recommendation agent',rec)]: audit(c,i,a,d)
    return i
def review(i,decision):
    if decision not in ('Approved','Rejected'): raise ValueError('Invalid decision')
    with connect() as c:
        if c.execute("UPDATE incidents SET status=? WHERE id=? AND status='Pending review'",(decision,i)).rowcount!=1: raise ValueError('Incident not pending review')
        audit(c,i,'Human review',decision)
class Handler(BaseHTTPRequestHandler):
    def reply(self,data,status=200):
        b=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if urlsplit(self.path).path=='/':
            self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(Path(__file__).with_name('index.html').read_bytes()); return
        if urlsplit(self.path).path=='/api/state':
            with connect() as c: self.reply({k:[dict(r) for r in c.execute(q)] for k,q in [('incidents','SELECT * FROM incidents ORDER BY id DESC'),('audit','SELECT * FROM audit ORDER BY id DESC')]}); return
        self.reply({'error':'Not found'},404)
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=20000: raise ValueError('Invalid request size')
            d=json.loads(self.rfile.read(n))
            if urlsplit(self.path).path=='/api/incidents': self.reply({'id':create(d['title'],d['description'])},201)
            elif urlsplit(self.path).path=='/api/review': review(int(d['id']),d['decision']); self.reply({'ok':True})
            else: self.reply({'error':'Not found'},404)
        except (ValueError,KeyError,TypeError) as e: self.reply({'error':str(e)},400)
if __name__=='__main__':
    init(); print('Open http://127.0.0.1:8000'); ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
