PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nodes (id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS edges (id TEXT PRIMARY KEY,origin TEXT NOT NULL REFERENCES nodes(id),destination TEXT NOT NULL REFERENCES nodes(id),seconds REAL NOT NULL CHECK(seconds>=0),metres REAL CHECK(metres IS NULL OR metres>=0),quality TEXT NOT NULL,payload TEXT NOT NULL,CHECK(origin<>destination));
CREATE TABLE IF NOT EXISTS services (id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trips (id TEXT PRIMARY KEY,origin TEXT NOT NULL REFERENCES nodes(id),destination TEXT NOT NULL REFERENCES nodes(id),service TEXT NOT NULL REFERENCES services(id),payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS guest_sessions (id TEXT PRIMARY KEY,token_hash TEXT NOT NULL UNIQUE,display_name TEXT NOT NULL,created_at REAL NOT NULL,expires_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY,request_json TEXT NOT NULL,result_json TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,owner_guest_id TEXT REFERENCES guest_sessions(id));
CREATE TABLE IF NOT EXISTS progress_events (id INTEGER PRIMARY KEY,session TEXT NOT NULL REFERENCES sessions(id),participant INTEGER NOT NULL,action TEXT NOT NULL,completed INTEGER NOT NULL,reported_at REAL NOT NULL);

CREATE INDEX IF NOT EXISTS sessions_by_guest ON sessions(owner_guest_id,created_at);
