import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class Store:
    def __init__(self, path, device):
        self.path, self.device = path, device
        with self.connect() as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text())

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def save(self, envelope):
        with self.connect() as db:
            db.execute("INSERT INTO messages(message_id,device_id,message_type,sender,payload_json,created_at) VALUES(?,?,?,?,?,?)",
                (envelope["message_id"], self.device, envelope["type"], envelope["payload"]["sender"],
                 json.dumps(envelope["payload"]), envelope["created_at"]))

    def list(self, limit=50, offset=0, pending=False):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM messages WHERE device_id=? " +
                ("AND status='stored' " if pending else "") + "ORDER BY created_at " +
                ("ASC " if pending else "DESC ") + "LIMIT ? OFFSET ?", (self.device, limit, offset))]

    def get(self, mid):
        with self.connect() as db:
            row = db.execute("SELECT * FROM messages WHERE message_id=? AND device_id=?", (mid, self.device)).fetchone()
            return dict(row) if row else None

    def displayed(self, mid):
        with self.connect() as db:
            now = utcnow()
            result = db.execute("UPDATE messages SET status='displayed',displayed_at=? WHERE message_id=? AND device_id=? AND status='stored'",
                                (now, mid, self.device))
            if result.rowcount:
                db.execute("INSERT OR IGNORE INTO message_events VALUES(?,?,?,?)", (mid, self.device, "displayed", now))

    @staticmethod
    def envelope(row):
        return {"message_id":row["message_id"], "type":row["message_type"],
                "created_at":row["created_at"], "payload":json.loads(row["payload_json"])}
