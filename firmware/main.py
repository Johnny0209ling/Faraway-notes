import time
import json
import network
import machine
import ubinascii
from umqtt.simple import MQTTClient
import config
from self_test import create_display
from display_manager import Display
from message_handler import parse
import weather_client

WEATHER_EVERY_MS = 20 * 60 * 1000  # Same period as the server cache
WEATHER_RETRY_MS = 60 * 1000


def refresh_weather(display):
    """Fetch weather for the idle screen. Weather is optional, so errors never stop the loop."""
    url = getattr(config, "SERVER_URL", "")
    if not url:
        return True
    try:
        display.show_weather(weather_client.fetch(url, getattr(config, "ACCESS_TOKEN", "")))
        print("Weather updated")
        return True
    except Exception as error:
        print("Weather failed:", error)
        return False


def create_mqtt_client(ident):
    options = {"port": config.MQTT_PORT, "user": config.MQTT_USER,
               "password": config.MQTT_PASSWORD, "keepalive": 60}
    # Plain MQTT must not depend on a library's optional TLS interface.
    if config.MQTT_TLS:
        options.update(ssl=True, ssl_params=config.MQTT_SSL_PARAMS)
    return MQTTClient(ident, config.MQTT_HOST, **options)


def run():
    oled = create_display(config)
    display = Display(oled, time.ticks_diff)
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    base = "iomt1/%s/faraway/%s" % (config.GROUP_ID, config.DEVICE_ID)
    client = None
    pending_acks = []
    retry_at = time.ticks_ms()
    last_ping = retry_at
    last_sync = retry_at
    weather_at = retry_at
    backoff = 1000

    def event(name, mid=None):
        data = {"event": name, "device_id": config.DEVICE_ID}
        if mid:
            data["message_id"] = mid
        # QoS0 avoids umqtt.simple recursive wait_msg while in a callback.
        # Periodic sync causes duplicate deliveries and repeats lost receipts.
        client.publish((base + "/up").encode(), json.dumps(data).encode(), retain=False, qos=0)

    def received(topic, raw):
        try:
            message = parse(raw)
            result = display.enqueue(message)
            print("down", message["message_id"], result)
            if result == "displayed" and message["message_id"] not in pending_acks:
                pending_acks.append(message["message_id"])
        except (ValueError, TypeError, KeyError) as error:
            print("Rejected packet:", error)

    while True:
        now = time.ticks_ms()
        display.tick(now, lambda mid: pending_acks.append(mid))
        try:
            if client is None and time.ticks_diff(now, retry_at) >= 0:
                if not wlan.isconnected():
                    wlan.active(True)
                    try:
                        wlan.disconnect()
                    except OSError:
                        pass
                    print("Wi-Fi connecting...")
                    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
                    start = time.ticks_ms()
                    while not wlan.isconnected():
                        if time.ticks_diff(time.ticks_ms(), start) > 15000:
                            raise OSError("Wi-Fi timeout")
                        display.tick(time.ticks_ms(), lambda mid: pending_acks.append(mid))
                        time.sleep_ms(50)
                    print("Wi-Fi connected:", wlan.ifconfig()[0])
                print("MQTT connecting...")
                ident = b"fn-device-" + ubinascii.hexlify(machine.unique_id())
                candidate = create_mqtt_client(ident)
                candidate.set_callback(received)
                candidate.connect()
                candidate.sock.settimeout(2)
                candidate.subscribe((base + "/down").encode(), qos=1)
                client = candidate
                print("MQTT connected; subscribed:", base + "/down")
                event("online")
                event("sync_request")
                last_ping = last_sync = now
                backoff = 1000
            if client is not None:
                if not wlan.isconnected():
                    raise OSError("Wi-Fi disconnected")
                client.check_msg()
                while pending_acks:
                    event("displayed", pending_acks[0])
                    pending_acks.pop(0)
                if time.ticks_diff(now, last_ping) >= 20000:
                    client.ping()
                    last_ping = now
                if time.ticks_diff(now, last_sync) >= 30000:
                    event("sync_request")
                    last_sync = now
                # HTTP can block up to 5 s, so only fetch while no message is on screen.
                if (display.active is None and not display.queue
                        and time.ticks_diff(now, weather_at) >= 0):
                    ok = refresh_weather(display)
                    weather_at = time.ticks_add(time.ticks_ms(),
                                                WEATHER_EVERY_MS if ok else WEATHER_RETRY_MS)
        except (OSError, ValueError) as error:
            print("Network retry:", error)
            if client:
                try:
                    client.disconnect()
                except OSError:
                    pass
            client = None
            if not wlan.isconnected():
                try:
                    wlan.active(False)
                except OSError:
                    pass
            retry_at = time.ticks_add(time.ticks_ms(), backoff)
            backoff = min(backoff*2, 30000)
        time.sleep_ms(50)


if __name__ == "__main__":
    run()
