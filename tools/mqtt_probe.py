"""Independent topic monitor and Hello publisher; never fabricates display receipts."""
import argparse
import json
import time
import uuid
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from server.config import Settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["publish", "subscribe"])
    args = parser.parse_args()
    s = Settings()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="fn-probe-"+uuid.uuid4().hex[:12])
    if s.user:
        client.username_pw_set(s.user, s.password)
    if s.tls:
        client.tls_set()
    def connected(c, u, f, reason, props):
        if reason != 0:
            print("Broker rejected", reason)
            return
        c.subscribe(s.base + "/#", qos=1)
        if args.mode == "publish":
            data = {"message_id":uuid.uuid4().hex, "type":"text", "created_at":datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "payload":{"sender":"Probe", "content":"Hello!"}}
            c.publish(s.base+"/down", json.dumps(data), qos=1, retain=False)
    client.on_connect = connected
    client.on_message = lambda c,u,m: print(m.topic, m.payload.decode())
    client.connect(s.host, s.port, 60)
    client.loop_start()
    try:
        time.sleep(60)
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
