import json


def parse(raw):
    if len(raw) > 1024:
        raise ValueError("Packet too large")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("type") != "text":
        raise ValueError("Expected text envelope")
    mid = data.get("message_id")
    if not isinstance(mid, str) or not 1 <= len(mid) <= 80:
        raise ValueError("Invalid message ID")
    if not isinstance(data.get("created_at"), str):
        raise ValueError("Missing created_at")
    p = data.get("payload")
    if not isinstance(p, dict):
        raise ValueError("Invalid payload")
    for key, limit in (("sender", 16), ("content", 100)):
        value = p.get(key)
        if not isinstance(value, str) or not 1 <= len(value) <= limit:
            raise ValueError("Invalid " + key)
        if any(ord(c) < 32 or ord(c) > 126 for c in value):
            raise ValueError("MVP supports printable ASCII only")
    return data
