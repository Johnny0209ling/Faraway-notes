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

    def __post_init__(self):
        for value in (self.group, self.device):
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
                raise ValueError("Invalid topic identifier")

    @property
    def base(self):
        return f"sc104/{self.group}/faraway/{self.device}"
