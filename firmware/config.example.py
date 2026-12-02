WIFI_SSID = ""
WIFI_PASSWORD = ""
MQTT_HOST = ""  # Explicitly choose your broker
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASSWORD = None
MQTT_TLS = False
MQTT_SSL_PARAMS = {}  # Configure certificate validation for your MicroPython version
GROUP_ID = "group_demo"
DEVICE_ID = "board001"
SCL = 4
SDA = 5
OLED_HEIGHT = 32  # Confirm actual panel: 32 or 64
OLED_ADDRESS = 0x3C  # Must be present in scan
# Weather: Flask address reachable from the board, e.g. "http://192.168.1.10:5000".
# Leave empty to disable weather. The board needs HTTP_HOST=0.0.0.0 on the server.
SERVER_URL = ""
ACCESS_TOKEN = ""  # Same invitation token as the server; do not commit the real value
