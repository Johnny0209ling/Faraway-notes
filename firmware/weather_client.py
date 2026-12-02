def lines(data):
    """Validate the server weather JSON and turn it into OLED lines (max 16 chars)."""
    if not isinstance(data, dict):
        raise ValueError("Invalid weather")
    city, summary = data.get("city"), data.get("summary")
    temperature, humidity = data.get("temperature"), data.get("humidity")
    for text in (city, summary):
        if not isinstance(text, str) or not 1 <= len(text) <= 16:
            raise ValueError("Invalid weather text")
        if any(ord(c) < 32 or ord(c) > 126 for c in text):
            raise ValueError("Weather text must be ASCII")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
        raise ValueError("Invalid temperature")
    if isinstance(humidity, bool) or not isinstance(humidity, int) or not 0 <= humidity <= 100:
        raise ValueError("Invalid humidity")
    return [city, "%.1fC H%d%%" % (temperature, humidity), summary,
            "Waiting (old)" if data.get("stale") else "Waiting..."]


def fetch(url, token):
    try:
        import requests
    except ImportError:
        import urequests as requests
    response = requests.get(url + "/api/device/weather",
                            headers={"Authorization": "Bearer " + token}, timeout=5)
    try:
        if response.status_code != 200:
            raise OSError("Weather HTTP %d" % response.status_code)
        return lines(response.json())
    finally:
        response.close()
