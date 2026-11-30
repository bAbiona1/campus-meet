import json
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from store import connect, storage_backend

VERSION = '001_initial'
TABLES = {
    'metadata': {'key', 'value'},
    'sources': {'id', 'payload'},
    'nodes': {'id', 'payload'},
    'edges': {'id', 'origin', 'destination', 'seconds', 'metres', 'quality', 'payload'},
    'services': {'id', 'payload'},
    'trips': {'id', 'origin', 'destination', 'service', 'payload'},
    'guest_sessions': {'id', 'token_hash', 'display_name', 'created_at', 'expires_at'},
    'sessions': {'id', 'request_json', 'result_json', 'created_at', 'owner_guest_id'},
    'progress_events': {'id', 'session', 'participant', 'action', 'completed', 'reported_at'},
    'shared_meetings': {'id', 'organizer', 'options_json', 'version', 'revision', 'published_session', 'published_revision', 'locked_at', 'created_at'},
    'shared_members': {'meeting', 'slot', 'guest', 'name', 'details_json', 'ready'},
    'shared_invitations': {'token_hash', 'meeting', 'slot', 'expires_at', 'revoked', 'claimed_by'},
    'shared_publications': {'session', 'meeting', 'revision'},
    'stage_reports': {'session', 'participant', 'stage_id', 'stage_index', 'first_step', 'last_step', 'reported_at'},
    'schema_migrations': {'version', 'applied_at'},
}

def verify(db):
    rows = db.execute(
        'SELECT table_name,column_name FROM information_schema.columns '
        "WHERE table_schema='campus_meet'"
    ).fetchall()
    actual = {}
    for row in rows:
        actual.setdefault(row['table_name'], set()).add(row['column_name'])
    missing = {
        table: sorted(columns - actual.get(table, set()))
        for table, columns in TABLES.items()
        if columns - actual.get(table, set())
    }
    if missing:
        raise RuntimeError('PostgreSQL schema is incomplete or incompatible: ' + json.dumps(missing, sort_keys=True))

    version = db.execute(
        'SELECT version FROM campus_meet.schema_migrations WHERE version=?',
        (VERSION,),
    ).fetchone()
    if not version:
        raise RuntimeError('PostgreSQL schema migration version is missing')

    privileges = db.execute(
        "SELECT has_schema_privilege('anon','campus_meet','USAGE') AS anon_usage, "
        "has_schema_privilege('authenticated','campus_meet','USAGE') AS authenticated_usage, "
        "has_schema_privilege('service_role','campus_meet','USAGE') AS service_role_usage"
    ).fetchone()
    if any(privileges[name] for name in ('anon_usage', 'authenticated_usage', 'service_role_usage')):
        raise RuntimeError('A Supabase Data API role can access the private campus_meet schema')

    rls = db.execute(
        'SELECT relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace '
        "WHERE n.nspname='campus_meet' AND c.relkind='r'"
    ).fetchall()
    if len(rls) != len(TABLES) or not all(row[0] for row in rls):
        raise RuntimeError('Row-level security is not enabled on every private table')
    return {'version': VERSION, 'tables': len(TABLES), 'data_api_roles_denied': True, 'rls_enabled': len(rls)}

def main():
    if storage_backend() != 'postgres':
        raise SystemExit('Set CAMPUS_MEET_STORAGE=postgres and DATABASE_URL first.')
    migration = (ROOT / 'database' / 'migrations' / (VERSION + '.sql')).read_text(encoding='utf-8')
    with closing(connect()) as db, db:
        db.execute('SELECT pg_advisory_xact_lock(731942603115)')
        schema_exists = db.execute("SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='campus_meet')").fetchone()[0]
        version_table = db.execute("SELECT to_regclass('campus_meet.schema_migrations')").fetchone()[0]
        if not version_table:
            if schema_exists:
                existing = db.execute(
                    "SELECT count(*) FROM information_schema.tables WHERE table_schema='campus_meet'"
                ).fetchone()[0]
                if existing:
                    raise RuntimeError('The target campus_meet schema has unversioned tables; refusing to alter it.')
            db.executescript(migration)
            db.execute('INSERT INTO campus_meet.schema_migrations(version) VALUES (?)', (VERSION,))
            action = 'applied'
        else:
            known = db.execute('SELECT version FROM campus_meet.schema_migrations ORDER BY version').fetchall()
            versions = {row['version'] for row in known}
            if versions != {VERSION}:
                raise RuntimeError('Target has unexpected migration versions: ' + ', '.join(sorted(versions)))
            action = 'already_current'
        result = verify(db)
    print(json.dumps({'action': action, 'verification': result}, sort_keys=True))

if __name__ == '__main__':
    main()
