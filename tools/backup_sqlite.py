import argparse
import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description='Create a consistent private SQLite backup with the SQLite backup API.')
    parser.add_argument('--db', type=Path, default=ROOT / 'database' / 'campus.db')
    args = parser.parse_args()
    source = args.db.resolve()
    backup_dir = ROOT / 'database' / 'backups'
    if not source.is_file() or source.parent == backup_dir.resolve():
        raise SystemExit('Choose the existing active SQLite database, not a backup file.')
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    target_path = backup_dir / (source.stem + '-before-deployment-' + stamp + '.sqlite')
    src = sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)
    target = sqlite3.connect(target_path)
    try:
        src.backup(target)
        integrity = target.execute('PRAGMA integrity_check').fetchone()[0]
        if integrity != 'ok':
            raise RuntimeError('SQLite backup integrity check failed: ' + integrity)
    except Exception:
        target.close()
        src.close()
        target_path.unlink(missing_ok=True)
        raise
    target.close()
    src.close()
    digest = hashlib.sha256(target_path.read_bytes()).hexdigest()
    print('backup=' + str(target_path))
    print('integrity=' + integrity)
    print('sha256=' + digest)

if __name__ == '__main__':
    main()
