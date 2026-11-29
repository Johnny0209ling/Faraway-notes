import json
from types import SimpleNamespace
from server.config import Settings
from server.mqtt_service import MQTTService


def test_uplink_validation_and_resubscribe():
    s = Settings()
    events = []
    service = MQTTService(s, events.append)
    subscriptions = []
    fake = SimpleNamespace(subscribe=lambda topic, qos: subscriptions.append((topic, qos)))
    service.connected(fake, None, None, 0, None)
    assert subscriptions == [(s.base + "/up", 1)]
    for topic, payload in [(s.base+"/up", b'{"event":"online"}'), ("wrong", b'{}'), (s.base+"/up", b'{')]:
        service.received(None, None, SimpleNamespace(topic=topic, payload=payload))
    assert events == [{"event":"online"}]
    assert not service.publish({})
