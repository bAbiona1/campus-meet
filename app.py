import os
from pathlib import Path

from flask import Flask

from store import ROOT, storage_backend
from vercel_adapter import create_wsgi_app

if storage_backend() != 'postgres':
    raise RuntimeError('Set CAMPUS_MEET_STORAGE=postgres for Vercel; SQLite is local-only.')
if not os.environ.get('DATABASE_URL'):
    raise RuntimeError('DATABASE_URL must be configured as a server-side Vercel environment variable.')

app = Flask(__name__)
app.wsgi_app = create_wsgi_app(
    ROOT / 'database' / 'campus.db',
    secure_cookies=True,
    tile_cache_dir=Path('/tmp/campus-meet-tile-cache'),
)
