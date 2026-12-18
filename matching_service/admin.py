"""Opt-in local administrator extension; no production identity claims."""
import os, sqlite3, json, hmac
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager

DEFAULT = {'allow_seeker_matching': True, 'allow_recruiter_matching': True, 'allow_profile_updates': True}

def enabled():
    return bool(os.environ.get('MATCHING_ADMIN_TOKEN'))

@contextmanager
def db():
    path = Path(os.environ.get('MATCHING_ADMIN_DB', 'admin_state.sqlite3'))
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=10)
    try:
        with c:
            c.execute('CREATE TABLE IF NOT EXISTS policy (id INTEGER PRIMARY KEY, value TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, at TEXT, kind TEXT, payload TEXT)')
            yield c
    finally:
        c.close()

def event(kind, payload):
    if enabled():
        with db() as c:
            c.execute('INSERT INTO events(at,kind,payload) VALUES(?,?,?)', (datetime.now(timezone.utc).isoformat(),kind,json.dumps(payload)))

def policy():
    if not enabled(): return dict(DEFAULT)
    with db() as c:
        row = c.execute('SELECT value FROM policy WHERE id=1').fetchone()
    return json.loads(row[0]) if row else dict(DEFAULT)

def authorized(header):
    token = os.environ.get('MATCHING_ADMIN_TOKEN', '')
    return bool(token) and hmac.compare_digest(header.encode(), ('Bearer '+token).encode())

def handle(method, path, body, header):
    if not authorized(header):
        event('admin_access', {'outcome':'denied','operation':path})
        return 403, {'detail':'Administrator authorization required'}
    if path == '/admin-api/policy' and method == 'POST':
        if set(body) != set(DEFAULT) or any(type(v) is not bool for v in body.values()):
            return 400, {'detail':'All three policy flags must be boolean'}
        with db() as c:
            c.execute('INSERT OR REPLACE INTO policy VALUES(1,?)',(json.dumps(body),))
            c.execute('INSERT INTO events(at,kind,payload) VALUES(?,?,?)',(datetime.now(timezone.utc).isoformat(),'policy_change',json.dumps(body)))
        return 200, {'policy':body}
    if method == 'GET' and path == '/admin-api/policy': return 200, {'policy':policy()}
    if method == 'GET' and path in ('/admin-api/review','/admin-api/audit'):
        event('admin_access', {'outcome':'allowed','operation':path})
        kinds = ('status', 'policy_denial') if path.endswith('review') else ('data_access','admin_access','policy_change','policy_denial')
        with db() as c:
            rows = c.execute('SELECT id,at,kind,payload FROM events WHERE kind IN ('+','.join('?' for _ in kinds)+') ORDER BY id DESC LIMIT 200', kinds).fetchall()
        return 200, {'records':[{'id':i,'at':at,'kind':k,'data':json.loads(p)} for i,at,k,p in rows]}
    return 404, {'detail':'Unknown admin operation'}

def blocked(method,path):
    if not enabled() or method != 'POST': return False
    key = None
    if path == '/api/v1/recommendations' or path.startswith('/api/v1/matching-requests/'): key='allow_seeker_matching'
    elif path == '/api/v1/candidate-recommendations': key='allow_recruiter_matching'
    elif path.startswith('/api/v1/profiles'): key='allow_profile_updates'
    if key and not policy()[key]:
        event('policy_denial', {'operation':path,'policy':key})
        return True
    return False
