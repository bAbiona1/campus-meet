CREATE TABLE IF NOT EXISTS shared_meetings (
 id TEXT PRIMARY KEY,organizer TEXT NOT NULL REFERENCES guest_sessions(id),options_json TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 1,revision INTEGER NOT NULL DEFAULT 1,published_session TEXT,
 published_revision INTEGER,locked_at REAL,created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS shared_members (
 meeting TEXT NOT NULL REFERENCES shared_meetings(id) ON DELETE CASCADE,slot INTEGER NOT NULL,
 guest TEXT REFERENCES guest_sessions(id),name TEXT NOT NULL,details_json TEXT,ready INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY(meeting,slot),UNIQUE(meeting,guest)
);
CREATE TABLE IF NOT EXISTS shared_invitations (
 token_hash TEXT PRIMARY KEY,meeting TEXT NOT NULL REFERENCES shared_meetings(id) ON DELETE CASCADE,
 slot INTEGER NOT NULL,expires_at REAL NOT NULL,revoked INTEGER NOT NULL DEFAULT 0,claimed_by TEXT REFERENCES guest_sessions(id)
);
CREATE TABLE IF NOT EXISTS shared_publications (
 session TEXT PRIMARY KEY REFERENCES sessions(id),meeting TEXT NOT NULL REFERENCES shared_meetings(id) ON DELETE CASCADE,revision INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS stage_reports (
 session TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,participant INTEGER NOT NULL,
 stage_id TEXT NOT NULL,stage_index INTEGER NOT NULL,first_step INTEGER NOT NULL,last_step INTEGER NOT NULL,
 reported_at REAL NOT NULL,PRIMARY KEY(session,participant,stage_id)
);
CREATE INDEX IF NOT EXISTS shared_members_by_guest ON shared_members(guest,meeting);
