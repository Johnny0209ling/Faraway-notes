import json
import sqlite3
from datetime import datetime, timedelta, timezone
import pytest
from server.app import create_app
from server.config import Settings
from tests.test_api import Bus, setup  # noqa: F401  (setup is a pytest fixture)


def later(**delta):
    return (datetime.now(timezone.utc) + timedelta(**delta)).isoformat()


def capsule(client, headers, deliver_at, content='Open me'):
    return client.post('/api/capsules', json={'sender':'Friend', 'content':content,
                                              'deliver_at':deliver_at}, headers=headers)


def make_due(app, mid):
    with app.extensions['store'].connect() as db:
        db.execute("UPDATE messages SET scheduled_at='2000-01-01T00:00:00Z' WHERE message_id=?", (mid,))


def sync(app):
    app.extensions['on_event']({'event':'sync_request', 'device_id':app.extensions['store'].device})


def test_capsule_waits_until_due(setup):
    s, app, client, headers = setup
    r = capsule(client, headers, later(hours=2))
    assert r.status_code == 201 and r.json['status'] == 'stored'
    mid = r.json['message_id']
    bus = app.extensions['transport']
    assert bus.sent == []  # Never published at creation time
    # Not due yet, so sync would not resend it. (Checked directly: sync is throttled to once per 5 s.)
    assert app.extensions['store'].list(pending=True) == []
    make_due(app, mid)
    sync(app)
    assert bus.sent[0]['message_id'] == mid
    assert bus.sent[0]['payload']['content'] == 'Open me'


def test_sealed_content_is_hidden_until_due(setup):
    s, app, client, headers = setup
    mid = capsule(client, headers, later(days=1), 'Secret').json['message_id']
    row = client.get('/api/messages/'+mid, headers=headers).json
    assert row['sealed'] is True and 'Secret' not in json.dumps(row)
    assert 'Secret' not in client.get('/api/messages', headers=headers).get_data(as_text=True)
    make_due(app, mid)
    row = client.get('/api/messages/'+mid, headers=headers).json
    assert row['sealed'] is False and json.loads(row['payload_json'])['content'] == 'Secret'


def test_early_receipt_does_not_open_capsule(setup):
    s, app, client, headers = setup
    mid = capsule(client, headers, later(hours=1)).json['message_id']
    app.extensions['on_event']({'event':'displayed', 'message_id':mid, 'device_id':s.device})
    assert app.extensions['store'].get(mid)['status'] == 'stored'
    make_due(app, mid)
    app.extensions['on_event']({'event':'displayed', 'message_id':mid, 'device_id':s.device})
    assert app.extensions['store'].get(mid)['status'] == 'displayed'


def test_capsule_survives_restart(setup):
    s, app, client, headers = setup
    mid = capsule(client, headers, later(hours=1)).json['message_id']
    make_due(app, mid)
    restarted = create_app(s, Bus, False)
    sync(restarted)
    assert restarted.extensions['transport'].sent[0]['message_id'] == mid


def test_beijing_time_is_converted_to_utc(setup):
    s, app, client, headers = setup
    local = (datetime.now(timezone(timedelta(hours=8))) + timedelta(days=2)).replace(microsecond=0)
    r = capsule(client, headers, local.isoformat())
    assert r.json['scheduled_at'] == local.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


@pytest.mark.parametrize('deliver_at', [None, '', 'tomorrow', 123, '2030-01-01T08:00:00',
                                        later(seconds=10), later(days=366), later(hours=-1)])
def test_invalid_delivery_time(setup, deliver_at):
    s, app, client, headers = setup
    assert capsule(client, headers, deliver_at).status_code == 400


@pytest.mark.parametrize('body', [None, {'sender':'F', 'content':'你好'}, {'sender':'F', 'content':'x'*101},
                                  {'sender':'F', 'content':'Hi', 'device_id':'other'}])
def test_invalid_capsule_content(setup, body):
    s, app, client, headers = setup
    if isinstance(body, dict):
        body = dict(body, deliver_at=later(hours=1))
    assert client.post('/api/capsules', json=body, headers=headers).status_code == 400


def test_capsule_rate_limit_and_auth(setup):
    s, app, client, headers = setup
    assert client.post('/api/capsules', json={}).status_code == 401
    assert capsule(client, headers, later(hours=1)).status_code == 201
    assert capsule(client, headers, later(hours=1)).status_code == 429


def test_old_database_gets_new_column(tmp_path):
    path = str(tmp_path/'old.db')
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE messages (message_id TEXT PRIMARY KEY, device_id TEXT NOT NULL, "
                   "message_type TEXT NOT NULL, sender TEXT NOT NULL, payload_json TEXT NOT NULL, "
                   "status TEXT NOT NULL DEFAULT 'stored', created_at TEXT NOT NULL, displayed_at TEXT)")
        db.execute("INSERT INTO messages VALUES('old','board001','text','F','{\"sender\":\"F\",\"content\":\"Hi\"}',"
                   "'stored','2026-11-23T00:00:00Z',NULL)")
    app = create_app(Settings(database=path, token='a'*32), Bus, False)
    sync(app)
    assert app.extensions['transport'].sent[0]['message_id'] == 'old'
