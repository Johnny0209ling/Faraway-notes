import json
import logging
import uuid
import paho.mqtt.client as mqtt


class MQTTService:
    def __init__(self, settings, on_event):
        self.settings = settings
        self.on_event = on_event
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id="fn-server-" + uuid.uuid4().hex[:12])
        self.client.max_queued_messages_set(100)
        self.client.reconnect_delay_set(1, 30)
        if settings.user:
            self.client.username_pw_set(settings.user, settings.password)
        if settings.tls:
            self.client.tls_set()
        self.client.on_connect = self.connected
        self.client.on_message = self.received

    def connected(self, client, userdata, flags, reason, properties):
        if reason == 0:
            client.subscribe(self.settings.base + "/up", qos=1)

    def received(self, client, userdata, msg):
        if msg.topic != self.settings.base + "/up" or len(msg.payload) > 1024:
            return
        try:
            self.on_event(json.loads(msg.payload))
        except (ValueError, TypeError, KeyError):
            logging.warning("Invalid uplink packet")
        except Exception:
            logging.exception("Uplink processing failed")

    def publish(self, envelope):
        if not self.client.is_connected():
            return False
        return self.client.publish(self.settings.base + "/down", json.dumps(envelope),
                                   qos=1, retain=False).rc == mqtt.MQTT_ERR_SUCCESS

    def start(self):
        self.client.connect_async(self.settings.host, self.settings.port, 60)
        self.client.loop_start()

    def stop(self):
        self.client.disconnect()
        self.client.loop_stop()
