import json
import logging
import threading
import time
import urllib.parse
import urllib.request
from server.db import utcnow

OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
RETRY_SECONDS = 60
# WMO weather codes used by Open-Meteo, shortened to fit one 16-character OLED line.
SUMMARIES = ((0, 0, "Clear"), (1, 2, "Few clouds"), (3, 3, "Overcast"), (45, 48, "Fog"),
             (51, 57, "Drizzle"), (61, 67, "Rain"), (71, 77, "Snow"), (80, 82, "Showers"),
             (85, 86, "Snow shower"), (95, 99, "Thunder"))


def summary(code):
    for low, high, text in SUMMARIES:
        if low <= code <= high:
            return text
    return "Unknown"


class WeatherService:
    """Fetch current weather from Open-Meteo and cache it for the device."""

    def __init__(self, settings, fetch=None, clock=time.monotonic):
        self.settings = settings
        self.fetch = fetch or self.fetch_open_meteo
        self.clock = clock
        self.lock = threading.Lock()
        self.cached = None
        self.fetched_at = None
        self.retry_at = float("-inf")

    def fetch_open_meteo(self):
        query = urllib.parse.urlencode({
            "latitude": self.settings.latitude, "longitude": self.settings.longitude,
            "current": "temperature_2m,relative_humidity_2m,weather_code", "timezone": "UTC"})
        with urllib.request.urlopen(OPEN_METEO + "?" + query, timeout=5) as response:
            return json.loads(response.read(65536))

    def normalize(self, data):
        current = data["current"]
        temperature = current["temperature_2m"]
        humidity = current["relative_humidity_2m"]
        code = current["weather_code"]
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
            raise ValueError("Invalid temperature")
        for value in (humidity, code):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("Invalid humidity or weather code")
        return {"city": self.settings.city, "temperature": round(float(temperature), 1),
                "humidity": max(0, min(100, humidity)), "weather_code": code,
                "summary": summary(code), "updated_at": utcnow()}

    def get(self):
        """Return cached weather with a stale flag, or None when nothing was ever fetched."""
        with self.lock:
            now = self.clock()
            fresh = self.cached and now - self.fetched_at < self.settings.weather_ttl
            if not fresh and now >= self.retry_at:
                try:
                    self.cached = self.normalize(self.fetch())
                    self.fetched_at = now
                except (OSError, ValueError, KeyError, TypeError) as error:
                    # Avoid calling the upstream API on every request while it is down.
                    logging.warning("Weather fetch failed: %s", error)
                    self.retry_at = now + RETRY_SECONDS
            if not self.cached:
                return None
            return dict(self.cached, stale=now - self.fetched_at >= self.settings.weather_ttl)
