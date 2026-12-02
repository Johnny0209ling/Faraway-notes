PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS messages (
 message_id TEXT PRIMARY KEY, device_id TEXT NOT NULL, message_type TEXT NOT NULL,
 sender TEXT NOT NULL, payload_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'stored',
 created_at TEXT NOT NULL, displayed_at TEXT, scheduled_at TEXT
);
CREATE TABLE IF NOT EXISTS message_events (
 message_id TEXT PRIMARY KEY REFERENCES messages(message_id), device_id TEXT NOT NULL,
 event_type TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pending ON messages(device_id, status, created_at);
