import json


def parse(raw):
    if len(raw) > 1024:
        raise ValueError("Packet too large")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("type") not in ("text", "heart"):
        raise ValueError("Expected text or heart envelope")
    mid = data.get("message_id")
    if not isinstance(mid, str) or not 1 <= len(mid) <= 80:
        raise ValueError("Invalid message ID")
    if not isinstance(data.get("created_at"), str):
        raise ValueError("Missing created_at")
    p = data.get("payload")
    if not isinstance(p, dict):
        raise ValueError("Invalid payload")
    if data["type"] == "heart":
        # Only the "pulse" animation exists so far.
        if p.get("style") != "pulse":
            raise ValueError("Unsupported heart style")
        fields = (("sender", 16),)
    else:
        fields = (("sender", 16), ("content", 100))
    for key, limit in fields:
        value = p.get(key)
        if not isinstance(value, str) or not 1 <= len(value) <= limit:
            raise ValueError("Invalid " + key)
        if any(ord(c) < 32 or ord(c) > 126 for c in value):
            raise ValueError("MVP supports printable ASCII only")
    return data
