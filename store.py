import json,math,os,re,sqlite3,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parent

_PG_TABLES=('metadata','sources','nodes','edges','services','trips','guest_sessions','sessions','progress_events','shared_meetings','shared_members','shared_invitations','shared_publications','stage_reports','schema_migrations')
_PG_POOL=None
_PG_POOL_LOCK=threading.Lock()

def storage_backend():
    backend=os.environ.get('CAMPUS_MEET_STORAGE','sqlite').strip().lower()
    if backend not in ('sqlite','postgres'):raise ValueError('CAMPUS_MEET_STORAGE must be sqlite or postgres')
    return backend

def lock_sql(sql):
    return sql+' FOR UPDATE' if storage_backend()=='postgres' else sql

def _postgres_sql(sql):
    sql=re.sub(r'\bBEGIN\s+IMMEDIATE\b','BEGIN',sql,flags=re.IGNORECASE)
    sql=re.sub(r'\bPRAGMA\s+foreign_keys\s*=\s*ON\s*;?','',sql,flags=re.IGNORECASE)
    names='|'.join(_PG_TABLES)
    sql=re.sub(r'\b(FROM|JOIN|INTO|UPDATE|TABLE|REFERENCES)\s+(?!campus_meet\.|[A-Za-z_]+\.)('+names+r')\b',
               r'\1 campus_meet.\2',sql,flags=re.IGNORECASE)
    return sql.replace('?','%s')

class _PostgresRow(dict):
    def __init__(self,names,values):
        super().__init__(zip(names,values));self._values=values
    def __getitem__(self,key):
        if isinstance(key,int):return self._values[key]
        return super().__getitem__(key)

class _PostgresCursor:
    def __init__(self,cursor):self._cursor=cursor
    def _row(self,row):
        return None if row is None else _PostgresRow([item.name for item in self._cursor.description],row)
    def fetchone(self):return self._row(self._cursor.fetchone())
    def fetchall(self):return [self._row(row) for row in self._cursor.fetchall()]
    def __iter__(self):
        for row in self._cursor:yield self._row(row)
    @property
    def rowcount(self):return self._cursor.rowcount

class _PostgresConnection:
    def __init__(self,pool,connection):self._pool=pool;self._connection=connection;self._closed=False
    def execute(self,sql,params=None):
        cursor=self._connection.execute(_postgres_sql(sql),params,binary=True)
        return _PostgresCursor(cursor)
    def executemany(self,sql,params):
        cursor=self._connection.cursor()
        cursor.executemany(_postgres_sql(sql),params)
        return _PostgresCursor(cursor)
    def executescript(self,script):
        for statement in script.split(';'):
            if statement.strip():self.execute(statement)
    def commit(self):self._connection.commit()
    def rollback(self):self._connection.rollback()
    def close(self):
        if not self._closed:
            self._closed=True
            self._pool.putconn(self._connection)
    def __enter__(self):return self
    def __exit__(self,kind,value,traceback):
        try:
            if kind is None:self.commit()
            else:self.rollback()
        except Exception:
            self.rollback()
            raise
        finally:self.close()

def _postgres_pool():
    global _PG_POOL
    if _PG_POOL is not None:return _PG_POOL
    with _PG_POOL_LOCK:
        if _PG_POOL is not None:return _PG_POOL
        url=os.environ.get('DATABASE_URL','').strip()
        if not url:raise RuntimeError('DATABASE_URL is required when CAMPUS_MEET_STORAGE=postgres')
        from urllib.parse import urlsplit
        parsed=urlsplit(url)
        if parsed.scheme not in ('postgres','postgresql') or not parsed.hostname:
            raise RuntimeError('DATABASE_URL must be a PostgreSQL connection URI')
        if os.environ.get('VERCEL') and (parsed.port!=6543 or not parsed.hostname.endswith('.pooler.supabase.com')):
            raise RuntimeError('Vercel requires the Supabase transaction-pooler URI on port 6543')
        try:
            from psycopg_pool import ConnectionPool
        except ImportError as error:
            raise RuntimeError('Install psycopg[binary,pool] to use PostgreSQL storage') from error
        _PG_POOL=ConnectionPool(url,min_size=0,max_size=4,timeout=8,
                                kwargs={'sslmode':'require','connect_timeout':8,'prepare_threshold':None})
    return _PG_POOL

def database_errors():
    if storage_backend()=='postgres':
        try:
            from psycopg import Error
            from psycopg_pool import PoolTimeout
            return (sqlite3.Error,Error,PoolTimeout)
        except ImportError:pass
    return (sqlite3.Error,)

def connect(path=None):
    if storage_backend()=='postgres':
        pool=_postgres_pool()
        return _PostgresConnection(pool,pool.getconn(timeout=8))
    if path is None:path=ROOT/'database/campus.db'
    db=sqlite3.connect(path,timeout=15);db.row_factory=sqlite3.Row;db.execute('PRAGMA foreign_keys=ON');return db

def validate(data):
    if not isinstance(data,dict):raise ValueError('Expected a network object')
    for field in ('nodes','edges','sources','trips'):
        rows=data.get(field)
        if not isinstance(rows,list) or any(not isinstance(r,dict) for r in rows):raise ValueError(field+' must be a list')
        ids=[r.get('id') for r in rows]
        if any(not isinstance(i,str) or not i or len(i)>250 for i in ids) or len(set(ids))!=len(ids):raise ValueError('Duplicate/invalid '+field+' IDs')
    if not 1<=len(data['nodes'])<=60:raise ValueError('Keep 1–60 physical places in this prototype')
    if not isinstance(data.get('services'),dict):raise ValueError('Services must be an object')
    nodes={n['id'] for n in data['nodes']};sources={s['id'] for s in data['sources']}
    for n in data['nodes']:
        if not isinstance(n.get('label'),str) or type(n.get('meeting_allowed')) is not bool:raise ValueError('Node needs label and meeting_allowed boolean')
        if n.get('source') not in sources:raise ValueError('Unknown node source')
        coord=n.get('coord')
        if coord is not None and (not isinstance(coord,list) or len(coord)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in coord) or not -90<=coord[0]<=90 or not -180<=coord[1]<=180):raise ValueError('Invalid geographic coordinate')
    for e in data['edges']:
        if e.get('origin') not in nodes or e.get('destination') not in nodes or e['origin']==e['destination']:raise ValueError('Invalid walking edge endpoint')
        if e.get('source') not in sources or not e.get('description') or not e.get('evidence'):raise ValueError('Edge needs source, evidence and instructions')
        if e.get('quality') not in ('measured','derived','user_estimate','unverified'):raise ValueError('Invalid edge evidence category')
        if 'requires_estimates' in e and type(e['requires_estimates']) is not bool:raise ValueError('Access estimate control must be boolean')
        if 'shared_access_allowance' in e and (type(e['shared_access_allowance']) is not bool or e['shared_access_allowance'] and (e.get('seconds')!=60 or e.get('quality')!='unverified')):raise ValueError('Shared access allowance must be boolean and declare 60 estimated seconds')
        for k in ('seconds','metres'):
            v=e.get(k)
            if v is None and k=='metres':continue
            if type(v) not in (int,float) or not math.isfinite(v) or v<0:raise ValueError('Invalid direct-edge cost')
    for t in data['trips']:
        if t.get('origin') not in nodes or t.get('destination') not in nodes or t.get('service') not in data['services'] or t.get('source') not in sources:raise ValueError('Invalid timetable reference')
        if t.get('mode') not in ('bus','train'):raise ValueError('Invalid transport mode')
        for k in ('departure','arrival'):
            if not re.fullmatch(r'\d{1,2}:[0-5]\d:[0-5]\d',t.get(k,'')):raise ValueError('Invalid GTFS time')
    return data

def import_data(path,data):
    if storage_backend()!='sqlite':raise RuntimeError('Inventory replacement is supported only for local SQLite databases')
    validate(data)
    with connect(path) as db:
        for t in ('trips','edges','services','nodes','sources','metadata'):db.execute('DELETE FROM '+t)
        for k,v in data.items():
            if k not in ('nodes','edges','services','trips','sources'):db.execute('INSERT INTO metadata VALUES (?,?)',(k,json.dumps(v)))
        for table in ('sources','nodes'):
            db.executemany('INSERT INTO '+table+' VALUES (?,?)',[(r['id'],json.dumps(r)) for r in data[table]])
        db.executemany('INSERT INTO services VALUES (?,?)',[(id,json.dumps(s)) for id,s in data['services'].items()])
        for e in data['edges']:db.execute('INSERT INTO edges VALUES (?,?,?,?,?,?,?)',(e['id'],e['origin'],e['destination'],e['seconds'],e['metres'],e['quality'],json.dumps(e)))
        for t in data['trips']:db.execute('INSERT INTO trips VALUES (?,?,?,?,?)',(t['id'],t['origin'],t['destination'],t['service'],json.dumps(t)))

def initialize(path):
    if storage_backend()!='sqlite':raise RuntimeError('PostgreSQL requires the explicit migration and import commands')
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    migrate_guest_ownership(path)
    migrate_collaboration(path)
    with connect(path) as db:
        db.executescript((ROOT/'database/schema.sql').read_text(encoding='utf-8'))
        db.executescript((ROOT/'database/collaboration.sql').read_text(encoding='utf-8'))
        seeded=db.execute('SELECT count(*) FROM metadata').fetchone()[0]>0
    if not seeded:import_data(path,json.loads((ROOT/'data/network.json').read_text(encoding='utf-8')))

def load(path):
    with connect(path) as db:
        data={r['key']:json.loads(r['value']) for r in db.execute('SELECT * FROM metadata')}
        for table in ('nodes','edges','sources','trips'):data[table]=[json.loads(r[0]) for r in db.execute('SELECT payload FROM '+table+' ORDER BY id')]
        data['services']={r['id']:json.loads(r['payload']) for r in db.execute('SELECT * FROM services')}
    return data


def migrate_guest_ownership(path):
    """Back up an existing pre-guest DB once, before any additive DDL."""
    import datetime
    from contextlib import closing
    path=Path(path)
    if not path.exists():return None
    with closing(connect(path)) as db:
        exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sessions'").fetchone()
        if not exists:return None
        if 'owner_guest_id' in {r[1] for r in db.execute('PRAGMA table_info(sessions)')}:return None
        folder=path.parent/'backups';folder.mkdir(exist_ok=True)
        stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup=folder/(path.stem+'-before-guest-ownership-'+stamp+'.sqlite')
        with closing(sqlite3.connect(backup)) as target:db.backup(target)
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute("CREATE TABLE IF NOT EXISTS guest_sessions (id TEXT PRIMARY KEY,token_hash TEXT NOT NULL UNIQUE,display_name TEXT NOT NULL,created_at REAL NOT NULL,expires_at REAL NOT NULL)")
            if 'owner_guest_id' not in {r[1] for r in db.execute('PRAGMA table_info(sessions)')}:
                db.execute('ALTER TABLE sessions ADD COLUMN owner_guest_id TEXT REFERENCES guest_sessions(id)')
            db.execute('CREATE INDEX IF NOT EXISTS sessions_by_guest ON sessions(owner_guest_id,created_at)')
        return backup


def resolve_guest(path,token,now=None):
    import hashlib,time
    from contextlib import closing
    if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',token):return None
    now=time.time() if now is None else now
    with closing(connect(path)) as db:
        row=db.execute('SELECT id,display_name,created_at,expires_at FROM guest_sessions WHERE token_hash=? AND expires_at>?',(hashlib.sha256(token.encode()).hexdigest(),now)).fetchone()
    return dict(row) if row else None


def create_guest(path,name):
    import hashlib,secrets,time
    from contextlib import closing
    if not isinstance(name,str) or not 1<=len(name.strip())<=80:raise ValueError('Enter your name (1–80 characters).')
    token=secrets.token_urlsafe(32);now=time.time();guest=dict(id=secrets.token_hex(16),display_name=name.strip(),created_at=now,expires_at=now+30*86400)
    with closing(connect(path)) as db:
        with db:db.execute('INSERT INTO guest_sessions(id,token_hash,display_name,created_at,expires_at) VALUES (?,?,?,?,?)',(guest['id'],hashlib.sha256(token.encode()).hexdigest(),guest['display_name'],now,guest['expires_at']))
    return guest,token


def migrate_collaboration(path):
    """One additive collaboration migration, backed up before schema writes."""
    from contextlib import closing
    import datetime
    path=Path(path)
    if not path.exists():return
    with closing(connect(path)) as db:
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'sessions' not in tables or 'shared_meetings' in tables:return
        folder=path.parent/'backups';folder.mkdir(exist_ok=True)
        backup=folder/(path.stem+'-before-collaboration-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.sqlite')
        with closing(sqlite3.connect(backup)) as target:db.backup(target)
        db.executescript('BEGIN IMMEDIATE;\n'+(ROOT/'database/collaboration.sql').read_text(encoding='utf-8')+'\nCOMMIT;')
        return backup
