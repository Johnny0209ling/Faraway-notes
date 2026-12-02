import os
import re
from dataclasses import dataclass


@dataclass
class Settings:
    host: str = os.getenv("MQTT_HOST", "localhost")
    port: int = int(os.getenv("MQTT_PORT", "1883"))
    group: str = os.getenv("GROUP_ID", "group_demo")
    device: str = os.getenv("DEVICE_ID", "board001")
    token: str = os.getenv("ACCESS_TOKEN", "")
    database: str = os.getenv("DATABASE", "faraway.db")
    user: str = os.getenv("MQTT_USER", "")
    password: str = os.getenv("MQTT_PASSWORD", "")
    tls: bool = os.getenv("MQTT_TLS", "0") == "1"
    city: str = os.getenv("WEATHER_CITY", "Shanghai")
    latitude: float = float(os.getenv("WEATHER_LAT", "31.2304"))
    longitude: float = float(os.getenv("WEATHER_LON", "121.4737"))
    weather_ttl: int = int(os.getenv("WEATHER_TTL", "1200"))

    def __post_init__(self):
        for value in (self.group, self.device):
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
                raise ValueError("Invalid topic identifier")
        # The city is shown on one OLED line, which fits 16 ASCII characters.
        if not re.fullmatch(r"[ -~]{1,16}", self.city):
            raise ValueError("WEATHER_CITY must be 1-16 printable ASCII characters")
        if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            raise ValueError("Invalid weather coordinates")
        if not 900 <= self.weather_ttl <= 1800:
            raise ValueError("WEATHER_TTL must be 900-1800 seconds")

    @property
    def base(self):
        return f"iomt1/{self.group}/faraway/{self.device}"
