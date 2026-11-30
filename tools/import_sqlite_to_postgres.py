import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from store import connect, storage_backend

TABLE_KEYS = {
    'metadata': ('key',),
    'sources': ('id',),
    'nodes': ('id',),
    'edges': ('id',),
    'services': ('id',),
    'trips': ('id',),
    'guest_sessions': ('id',),
    'sessions': ('id',),
    'progress_events': ('id',),
    'shared_meetings': ('id',),
    'shared_members': ('meeting', 'slot'),
    'shared_invitations': ('token_hash',),
    'shared_publications': ('session',),
    'stage_reports': ('session', 'participant', 'stage_id'),
}
TABLE_ORDER = tuple(TABLE_KEYS)

def _sort_rows_by_keys(table, rows, columns):
    key_indexes = tuple(columns.index(key) for key in TABLE_KEYS[table])
    return sorted(rows, key=lambda row: tuple(row[index] for index in key_indexes))

def validate_backup(path):
    backup = Path(path).resolve()
    allowed = (ROOT / 'database' / 'backups').resolve()
    active = (ROOT / 'database' / 'campus.db').resolve()
    if backup == active or backup.parent != allowed or 'before' not in backup.name.lower():
        raise ValueError('Source must be a named preservation backup under database/backups, not the active database.')
    if not backup.is_file():
        raise ValueError('SQLite backup does not exist: ' + str(backup))
    return backup

def load_source(backup):
    uri = backup.as_uri() + '?mode=ro'
    db = sqlite3.connect(uri, uri=True)
    try:
        integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
        if integrity != 'ok':
            raise RuntimeError('SQLite backup integrity check failed: ' + integrity)
        foreign_key_violation = db.execute('PRAGMA foreign_key_check').fetchone()
        if foreign_key_violation:
            raise RuntimeError('SQLite backup contains a foreign-key violation; refusing import.')
        present = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing = set(TABLE_KEYS) - present
        if missing:
            raise RuntimeError('SQLite backup is missing required tables: ' + ', '.join(sorted(missing)))
        data = {}
        columns = {}
        for table, keys in TABLE_KEYS.items():
            columns[table] = [row[1] for row in db.execute('PRAGMA table_info("' + table + '")')]
            if not columns[table]:
                raise RuntimeError('SQLite backup has no columns for ' + table)
            order = ','.join('"' + key + '"' for key in keys)
            rows = [tuple(row) for row in db.execute('SELECT * FROM "' + table + '" ORDER BY ' + order)]
            data[table] = _sort_rows_by_keys(table, rows, columns[table])
        return data, columns
    finally:
        db.close()

def import_action(source, target):
    if all(not target[table] for table in TABLE_ORDER):
        return 'import'
    if all(source[table] == target[table] for table in TABLE_ORDER):
        return 'already_identical'
    raise RuntimeError('Target contains incompatible or partial data; no rows were changed.')

def read_target(db, columns):
    result = {}
    for table, keys in TABLE_KEYS.items():
        order = ','.join('"' + key + '"' for key in keys)
        rows = db.execute(
            'SELECT ' + ','.join('"' + column + '"' for column in columns[table]) +
            ' FROM campus_meet.' + table + ' ORDER BY ' + order
        ).fetchall()
        result[table] = _sort_rows_by_keys(
            table,
            [tuple(row[column] for column in columns[table]) for row in rows],
            columns[table],
        )
    return result

def verify_exact(source, target):
    for table in TABLE_ORDER:
        if source[table] != target[table]:
            raise RuntimeError(
                'Post-import row, identifier, or stored-content verification failed for table ' + table + '.'
            )

def summarize(source, columns, backup, action, dry_run):
    counts = {table: len(source[table]) for table in TABLE_ORDER}
    ownerless = sum(1 for row in source['sessions'] if row[columns['sessions'].index('owner_guest_id')] is None)
    return {
        'action': action if not dry_run else ('would_import' if action == 'import' else action),
        'backup': backup.name,
        'dry_run': dry_run,
        'counts': counts,
        'ownerless_sessions_preserved': ownerless,
        'snapshot_and_progress_contents_verified': action in ('already_identical', 'imported'),
    }

def main():
    parser = argparse.ArgumentParser(description='Import a verified SQLite preservation backup into the private Postgres schema.')
    parser.add_argument('--backup', required=True, help='SQLite backup file under database/backups; the active DB is refused.')
    parser.add_argument('--dry-run', action='store_true', help='Verify compatibility and report the proposed action without writing.')
    args = parser.parse_args()
    if storage_backend() != 'postgres':
        raise SystemExit('Set CAMPUS_MEET_STORAGE=postgres and DATABASE_URL first.')
    backup = validate_backup(args.backup)
    source, columns = load_source(backup)

    with closing(connect()) as db, db:
        db.execute('SELECT pg_advisory_xact_lock(731942603116)')
        versions = {
            row['version']
            for row in db.execute('SELECT version FROM campus_meet.schema_migrations')
        }
        if versions != {'001_initial'}:
            raise RuntimeError('Apply and verify the Postgres schema before importing.')
        target = read_target(db, columns)
        action = import_action(source, target)
        if action == 'import' and not args.dry_run:
            for table in TABLE_ORDER:
                names = ','.join('"' + column + '"' for column in columns[table])
                placeholders = ','.join('?' for _ in columns[table])
                statement = 'INSERT INTO campus_meet.' + table + ' (' + names + ') VALUES (' + placeholders + ')'
                db.executemany(statement, source[table])
            db.execute(
                "SELECT setval(pg_get_serial_sequence('campus_meet.progress_events','id'), "
                "COALESCE(MAX(id),1), COUNT(*)>0) FROM campus_meet.progress_events"
            )
            target = read_target(db, columns)
            verify_exact(source, target)
            action = 'imported'
        elif action == 'already_identical':
            verify_exact(source, target)
        report = summarize(source, columns, backup, action, args.dry_run)
    print(json.dumps(report, sort_keys=True))

if __name__ == '__main__':
    main()
