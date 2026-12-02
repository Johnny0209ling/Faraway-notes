"""Cover board MQTT libraries with different optional TLS interfaces."""
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import pytest

from firmware import display_manager, message_handler, self_test, weather_client


@pytest.fixture
def board_main(monkeypatch):
    for name in ("network", "machine", "ubinascii", "umqtt"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    simple = ModuleType("umqtt.simple")
    simple.MQTTClient = None
    monkeypatch.setitem(sys.modules, "umqtt.simple", simple)
    settings = SimpleNamespace(MQTT_HOST="broker.example", MQTT_PORT=1883,
                               MQTT_USER=None, MQTT_PASSWORD=None,
                               MQTT_TLS=False, MQTT_SSL_PARAMS={})
    for name, module in (("config", settings), ("self_test", self_test),
                         ("display_manager", display_manager),
                         ("message_handler", message_handler),
                         ("weather_client", weather_client)):
        monkeypatch.setitem(sys.modules, name, module)
    path = Path(__file__).resolve().parents[1] / "firmware" / "main.py"
    spec = importlib.util.spec_from_file_location("board_main_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PlainClient:
    # Deliberately has no SSL keyword arguments, matching the failing scenario.
    def __init__(self, client_id, server, port, user, password, keepalive):
        self.connection = (client_id, server, port, user, password, keepalive)


def test_plain_mqtt_does_not_require_ssl_params(board_main):
    board_main.MQTTClient = PlainClient
    client = board_main.create_mqtt_client(b"board-test")
    assert client.connection == (b"board-test", "broker.example", 1883,
                                  None, None, 60)


def test_enabled_tls_keeps_certificate_settings(board_main):
    class TLSClient:
        def __init__(self, client_id, server, port, user, password, keepalive,
                     ssl, ssl_params):
            self.tls = ssl
            self.params = ssl_params

    board_main.MQTTClient = TLSClient
    board_main.config.MQTT_TLS = True
    board_main.config.MQTT_PORT = 8883
    board_main.config.MQTT_SSL_PARAMS = {"ca_certs": "/cert/ca.pem"}
    client = board_main.create_mqtt_client(b"board-test")
    assert client.tls is True
    assert client.params == {"ca_certs": "/cert/ca.pem"}


def test_incompatible_tls_library_never_falls_back_to_plaintext(board_main):
    board_main.MQTTClient = PlainClient
    board_main.config.MQTT_TLS = True
    with pytest.raises(TypeError):
        board_main.create_mqtt_client(b"board-test")
