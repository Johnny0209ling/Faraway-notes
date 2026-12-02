import atexit
import hmac
import time
import uuid
from flask import Flask, jsonify, request, render_template
from werkzeug.exceptions import HTTPException
from firmware.message_handler import parse
from server.config import Settings
from datetime import datetime, timedelta, timezone
from server.db import Store, utcnow, schedule_time
from server.mqtt_service import MQTTService
from server.weather import WeatherService
import json


def create_app(settings=None, transport_factory=MQTTService, start_mqtt=True, weather=None):
    s = settings or Settings()
    if len(s.token) < 16:
        raise ValueError("Set ACCESS_TOKEN to a random string of at least 16 characters")
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 4096
    store = Store(s.database, s.device)
    weather = weather or WeatherService(s)
    last_sync = [float('-inf')]

    def on_event(data):
        if not isinstance(data, dict) or data.get("device_id") != s.device:
            return
        if data.get("event") == "displayed" and isinstance(data.get("message_id"), str):
            store.displayed(data["message_id"])
        elif data.get("event") == "sync_request" and time.monotonic()-last_sync[0] >= 5:
            last_sync[0] = time.monotonic()
            for row in store.list(limit=10, pending=True):
                transport.publish(store.envelope(row))

    transport = transport_factory(s, on_event)
    app.extensions.update(store=store, transport=transport, on_event=on_event)
    if start_mqtt:
        transport.start()
        atexit.register(transport.stop)

    def error(code, message, status):
        return jsonify(error={"code":code, "message":message}), status

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return error(exc.name.upper().replace(' ', '_'), exc.description, exc.code)

    @app.before_request
    def authenticate():
        if request.content_length and request.content_length > app.config['MAX_CONTENT_LENGTH']:
            return error('REQUEST_ENTITY_TOO_LARGE', 'Request exceeds 4096 bytes', 413)
        if request.path.startswith('/api/'):
            supplied = request.headers.get('Authorization', '')
            if not hmac.compare_digest(supplied.encode('utf-8'), ('Bearer '+s.token).encode('utf-8')):
                return error('UNAUTHORIZED', 'Invalid invitation token', 401)

    def build(data, kind='text'):
        """Validate a request body and return (envelope, error_response)."""
        if not isinstance(data, dict):
            return None, error('INVALID_MESSAGE', 'Expected JSON object', 400)
        if data.get('device_id', s.device) != s.device:
            return None, error('INVALID_DEVICE', 'Unknown device', 400)
        if kind == 'heart':
            payload = {"sender":data.get('sender'), "style":data.get('style', 'pulse')}
            hint = 'Use printable ASCII sender 1-16 characters; style must be pulse'
        else:
            payload = {"sender":data.get('sender'), "content":data.get('content')}
            hint = 'Use printable ASCII; sender 1-16, content 1-100 characters'
        envelope = {"message_id":uuid.uuid4().hex, "type":kind, "created_at":utcnow(), "payload":payload}
        try:
            # The board's own parser is the single source of truth for valid packets.
            parse(json.dumps(envelope))
        except (ValueError, TypeError):
            return None, error('INVALID_MESSAGE', hint, 400)
        return envelope, None

    def insert(envelope, scheduled_at=None):
        """Store a message; return False when rate limited."""
        # Durable per-device rate limit, including across service restarts.
        with store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            last = db.execute('SELECT created_at FROM messages WHERE device_id=? ORDER BY created_at DESC LIMIT 1', (s.device,)).fetchone()
            if last and (datetime.now(timezone.utc)-datetime.fromisoformat(last[0].replace('Z','+00:00'))).total_seconds() < 1:
                return False
            db.execute('INSERT INTO messages(message_id,device_id,message_type,sender,payload_json,created_at,scheduled_at) VALUES(?,?,?,?,?,?,?)',
                       (envelope['message_id'],s.device,envelope['type'],envelope['payload']['sender'],json.dumps(envelope['payload']),
                        envelope['created_at'],scheduled_at))
        return True

    def public(row):
        # Keep a capsule's content sealed until it is due, also in the API response.
        if row['scheduled_at'] and row['scheduled_at'] > schedule_time():
            payload = json.loads(row['payload_json'])
            return dict(row, payload_json=json.dumps({"sender": payload["sender"]}), sealed=True)
        return dict(row, sealed=False)

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.post('/api/messages')
    def send():
        return deliver('text')

    @app.post('/api/heart')
    def heart():
        return deliver('heart')

    def deliver(kind):
        data = request.get_json(silent=True)
        envelope, problem = build(data, kind)
        if problem:
            return problem
        if not insert(envelope):
            return error('RATE_LIMITED', 'Please wait one second', 429)
        try:
            queued = transport.publish(envelope)
        except (OSError, RuntimeError):
            queued = False
        # Stored is the fact. MQTT publish success does not mean OLED displayed.
        return jsonify(message_id=envelope['message_id'], status='stored', mqtt_queued=queued), 201

    @app.get('/api/messages')
    def history():
        try:
            limit, offset = int(request.args.get('limit', 20)), int(request.args.get('offset', 0))
            if not 1 <= limit <= 50 or offset < 0:
                raise ValueError()
        except ValueError:
            return error('INVALID_PAGINATION', 'limit 1-50; offset >= 0', 400)
        return jsonify(messages=[public(row) for row in store.list(limit, offset)])

    @app.get('/api/messages/<mid>')
    def status(mid):
        row = store.get(mid)
        return jsonify(public(row)) if row else error('NOT_FOUND', 'Message not found', 404)

    @app.post('/api/capsules')
    def capsule():
        data = request.get_json(silent=True)
        envelope, problem = build(data)
        if problem:
            return problem
        try:
            # The time must carry an explicit offset, e.g. 2026-12-25T08:00:00+08:00.
            when = datetime.fromisoformat(data.get('deliver_at'))
            if when.tzinfo is None:
                raise ValueError()
            when = when.astimezone(timezone.utc)
        except (TypeError, ValueError):
            return error('INVALID_CAPSULE', 'deliver_at must be ISO 8601 with a timezone offset', 400)
        now = datetime.now(timezone.utc)
        if not now + timedelta(minutes=1) <= when <= now + timedelta(days=365):
            return error('INVALID_CAPSULE', 'Delivery time must be 1 minute to 1 year from now', 400)
        scheduled_at = schedule_time(when)
        if not insert(envelope, scheduled_at):
            return error('RATE_LIMITED', 'Please wait one second', 429)
        # Not published now. The device's 30-second sync_request picks it up once due,
        # which also covers server restarts and devices that are offline at that time.
        return jsonify(message_id=envelope['message_id'], status='stored', scheduled_at=scheduled_at), 201

    @app.get('/api/device/weather')
    def device_weather():
        # Cached on the server so the board never calls the external weather API.
        data = weather.get()
        return jsonify(data) if data else error('WEATHER_UNAVAILABLE', 'Weather not available yet', 503)

    return app


if __name__ == '__main__':
    import os
    create_app().run(host=os.getenv('HTTP_HOST', '127.0.0.1'), port=int(os.getenv('PORT', 5000)), debug=False)
