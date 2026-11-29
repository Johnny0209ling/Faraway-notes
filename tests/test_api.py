import json
import pytest
from server.app import create_app
from server.config import Settings
from firmware.display_manager import Display
from firmware.message_handler import parse
from tests.test_firmware import OLED


class Bus:
    def __init__(self, settings, on_event):
        self.on_event = on_event
        self.sent = []
        self.online = True
    def publish(self, envelope):
        if self.online:
            self.sent.append(envelope)
        return self.online


@pytest.fixture
def setup(tmp_path):
    s = Settings(database=str(tmp_path/'test.db'), token='a'*32)
    app = create_app(s, Bus, False)
    app.testing = True
    return s, app, app.test_client(), {'Authorization':'Bearer '+s.token}


def test_simulated_full_loop_and_persistence(setup):
    s, app, client, headers = setup
    assert client.get('/').status_code == 200
    r = client.post('/api/messages', json={'sender':'Friend','content':'Hello!'}, headers=headers)
    assert r.status_code == 201
    mid = r.json['message_id']
    assert r.json['status'] == 'stored'
    transport = app.extensions['transport']
    device = Display(OLED())
    device.enqueue(parse(json.dumps(transport.sent[0])))
    ack = lambda mid: transport.on_event({'event':'displayed','message_id':mid,'device_id':s.device})
    device.tick(0, ack)
    assert client.get('/api/messages/'+mid, headers=headers).json['status'] == 'stored'
    device.tick(12000, ack)
    ack(mid)
    assert client.get('/api/messages/'+mid, headers=headers).json['status'] == 'displayed'
    with app.extensions['store'].connect() as db:
        assert db.execute('SELECT count(*) FROM message_events').fetchone()[0] == 1
    restarted = create_app(s, Bus, False)
    assert restarted.extensions['store'].get(mid)['status'] == 'displayed'


def test_offline_sync_and_wrong_device(setup):
    s, app, client, headers = setup
    bus = app.extensions['transport'];bus.online=False
    r=client.post('/api/messages',json={'sender':'F','content':'Hello'},headers=headers)
    assert r.status_code == 201 and not r.json['mqtt_queued']
    mid=r.json['message_id']
    bus.on_event({'event':'displayed','device_id':'wrong','message_id':mid})
    assert app.extensions['store'].get(mid)['status']=='stored'
    bus.online=True
    bus.on_event({'event':'sync_request','device_id':s.device})
    assert bus.sent[0]['message_id']==mid


@pytest.mark.parametrize('body', [None, [], {}, {'sender':'F','content':'你好'}, {'sender':'F','content':'x'*101}, {'sender':'F','content':'Hello','device_id':'other'}])
def test_invalid(setup,body):
    s,app,client,headers=setup
    assert client.post('/api/messages',json=body,headers=headers).status_code==400


def test_access_and_rate_limit(setup):
    s,app,client,headers=setup
    assert client.get('/api/messages').status_code==401
    assert client.get('/api/messages?limit=-1',headers=headers).status_code==400
    assert client.get('/api/messages/unknown',headers=headers).status_code==404
    body={'sender':'Friend','content':'Hello!'}
    assert client.post('/api/messages',json=body,headers=headers).status_code==201
    assert client.post('/api/messages',json=body,headers=headers).status_code==429


def test_large_body_and_unicode_auth(setup):
    s,app,client,headers=setup
    assert client.get('/api/messages',headers={'Authorization':'Bearer 中文'}).status_code==401
    assert client.post('/api/messages',data='x'*5000,headers=headers).status_code==413


def test_bounded_recovery(setup):
    s,app,client,headers=setup
    store=app.extensions['store']
    for index in range(15):
        store.save({'message_id':str(index),'type':'text','created_at':'2026-11-23T00:00:00Z',
                    'payload':{'sender':'F','content':'Hi'}})
    app.extensions['on_event']({'event':'sync_request','device_id':s.device})
    assert len(app.extensions['transport'].sent)==10
