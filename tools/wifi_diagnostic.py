"""Run on the board with mpremote; diagnose Wi-Fi before starting MQTT."""
import os
import sys
import time
import network
import config


def status_name(value):
    for name in ("STAT_IDLE", "STAT_CONNECTING", "STAT_WRONG_PASSWORD",
                 "STAT_NO_AP_FOUND", "STAT_CONNECT_FAIL", "STAT_GOT_IP"):
        if getattr(network, name, None) == value:
            return name
    return "UNKNOWN"


def run():
    print("Firmware:", sys.version)
    print("Board:", os.uname())
    ssid = config.WIFI_SSID
    password = config.WIFI_PASSWORD
    if not isinstance(ssid, str) or not 1 <= len(ssid.encode("utf-8")) <= 32:
        print("Invalid SSID configuration: expected 1-32 UTF-8 bytes.")
        return
    if not isinstance(password, str):
        print("Invalid password configuration: expected a string.")
        return
    print("SSID bytes:", len(ssid.encode("utf-8")))
    print("Password configured:", bool(password))
    wlan = network.WLAN(network.STA_IF)
    stage = "reset Wi-Fi interface"
    try:
        try:
            wlan.disconnect()
        except OSError:
            pass
        wlan.active(False)
        time.sleep_ms(1000)
        stage = "enable Wi-Fi interface"
        wlan.active(True)
        time.sleep_ms(500)
        stage = "scan hotspots"
        print("Scanning hotspots...")
        found = wlan.scan()
        matches = [ap for ap in found if ap[0] == ssid.encode("utf-8")]
        print("Visible hotspots:", len(found))
        print("Configured hotspot visible:", bool(matches))
        if matches:
            print("Target channel:", matches[0][2], "RSSI:", matches[0][3],
                  "Security:", matches[0][4])
        else:
            for ap in found:
                try:
                    name = ap[0].decode("utf-8")
                except UnicodeError:
                    continue
                if name.replace("\u2019", "'") == ssid.replace("\u2019", "'"):
                    print("Similar hotspot name with different spelling:", repr(name))
            print("Check hotspot visibility, compatibility mode and exact SSID spelling.")
        stage = "start Wi-Fi connection"
        print("Connecting...")
        wlan.connect(ssid, password)
        stage = "wait for Wi-Fi address"
        started = time.ticks_ms()
        previous = None
        while not wlan.isconnected():
            status = wlan.status()
            if status != previous:
                print("Wi-Fi status:", status, status_name(status))
                previous = status
            # Connection and driver status updates are asynchronous. Keep the
            # full observation window even if an early status reports failure.
            if time.ticks_diff(time.ticks_ms(), started) >= 20000:
                print("Connection timed out after 20 seconds. MQTT has not been tested.")
                return
            time.sleep_ms(250)
        print("Wi-Fi connected:", wlan.ifconfig())
        print("Wi-Fi OK. Next: run firmware/main.py to test MQTT.")
    except (OSError, ValueError, RuntimeError) as error:
        print("Failed stage:", stage)
        print("Wi-Fi error:", type(error).__name__, str(error))
        print("MQTT has not been tested.")
    finally:
        if not wlan.isconnected():
            try:
                wlan.active(False)
            except OSError:
                pass


if __name__ == "__main__":
    run()
