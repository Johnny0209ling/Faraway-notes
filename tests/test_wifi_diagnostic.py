"""Wi-Fi diagnostics must allow asynchronous connection attempts to finish."""
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace


def load_diagnostic(monkeypatch, connect_after):
    clock = SimpleNamespace(now=0)

    def advance(ms):
        clock.now += ms

    class WLAN:
        enabled = False
        started = None

        def active(self, enabled):
            self.enabled = enabled

        def disconnect(self):
            self.started = None

        def scan(self):
            return [(b"test-hotspot", b"123456", 6, -63, 3, False)]

        def connect(self, ssid, password):
            self.started = clock.now

        def status(self):
            return 201

        def isconnected(self):
            return (self.enabled and self.started is not None
                    and connect_after is not None
                    and clock.now - self.started >= connect_after)

        def ifconfig(self):
            return ("192.0.2.2", "255.255.255.0", "192.0.2.1", "192.0.2.1")

    wlan = WLAN()
    monkeypatch.setitem(sys.modules, "network", SimpleNamespace(
        STA_IF=0, WLAN=lambda _: wlan, STAT_NO_AP_FOUND=201))
    monkeypatch.setitem(sys.modules, "config", SimpleNamespace(
        WIFI_SSID="test-hotspot", WIFI_PASSWORD="test-only-password"))
    path = Path(__file__).resolve().parents[1] / "tools" / "wifi_diagnostic.py"
    spec = importlib.util.spec_from_file_location("wifi_diagnostic_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.os = SimpleNamespace(uname=lambda: ("esp32", "test-board"))
    module.time = SimpleNamespace(sleep_ms=advance, ticks_ms=lambda: clock.now,
                                  ticks_diff=lambda a, b: a - b)
    return module, wlan, clock


def test_early_no_ap_status_can_be_followed_by_success(monkeypatch, capsys):
    diagnostic, wlan, _ = load_diagnostic(monkeypatch, connect_after=1000)
    diagnostic.run()
    output = capsys.readouterr().out
    assert "201 STAT_NO_AP_FOUND" in output
    assert "Wi-Fi OK" in output
    assert wlan.isconnected()
    assert "test-only-password" not in output


def test_persistent_failure_waits_until_timeout_and_disables_radio(monkeypatch, capsys):
    diagnostic, wlan, clock = load_diagnostic(monkeypatch, connect_after=None)
    diagnostic.run()
    output = capsys.readouterr().out
    assert clock.now - wlan.started >= 20000
    assert "Connection timed out after 20 seconds" in output
    assert "Wi-Fi OK" not in output
    assert not wlan.enabled
    assert "test-only-password" not in output
