import json
import pytest
from firmware.display_manager import Display, HEART_FRAMES, HEART_STEP
from firmware.message_handler import parse
from tests.test_api import setup  # noqa: F401  (setup is a pytest fixture)
from tests.test_firmware import OLED, message


def heart(mid="h1", style="pulse", sender="Friend"):
    return {"message_id":mid, "type":"heart", "created_at":"2026-12-02T00:00:00Z",
            "payload":{"sender":sender, "style":style}}


def test_heart_full_loop(setup):
    s, app, client, headers = setup
    r = client.post('/api/heart', json={'sender':'Friend'}, headers=headers)
    assert r.status_code == 201 and r.json['status'] == 'stored' and r.json['mqtt_queued']
    sent = app.extensions['transport'].sent[0]
    assert sent['type'] == 'heart' and sent['payload'] == {'sender':'Friend', 'style':'pulse'}
    row = client.get('/api/messages/'+r.json['message_id'], headers=headers).json
    assert row['message_type'] == 'heart'
    device, acks = Display(OLED()), []
    device.enqueue(parse(json.dumps(sent)))
    for now in range(0, HEART_FRAMES*HEART_STEP+1, 50):
        device.tick(now, acks.append)
    assert acks == [r.json['message_id']]


def test_heart_resent_after_offline(setup):
    s, app, client, headers = setup
    bus = app.extensions['transport']
    bus.online = False
    mid = client.post('/api/heart', json={'sender':'F'}, headers=headers).json['message_id']
    bus.online = True
    app.extensions['on_event']({'event':'sync_request', 'device_id':s.device})
    assert bus.sent[0]['message_id'] == mid and bus.sent[0]['type'] == 'heart'


@pytest.mark.parametrize('body', [None, {}, {'sender':'你好'}, {'sender':'x'*17},
                                  {'sender':'F', 'style':'spin'}, {'sender':'F', 'device_id':'other'}])
def test_invalid_heart(setup, body):
    s, app, client, headers = setup
    assert client.post('/api/heart', json=body, headers=headers).status_code == 400


def test_heart_auth_and_rate_limit(setup):
    s, app, client, headers = setup
    assert client.post('/api/heart', json={'sender':'F'}).status_code == 401
    assert client.post('/api/heart', json={'sender':'F'}, headers=headers).status_code == 201
    assert client.post('/api/heart', json={'sender':'F'}, headers=headers).status_code == 429


@pytest.mark.parametrize('raw', [heart(style="spin"), heart(style=None), heart(sender=""),
                                 dict(heart(), type="pixel")])
def test_device_rejects_bad_heart(raw):
    with pytest.raises((ValueError, TypeError)):
        parse(json.dumps(raw))


@pytest.mark.parametrize('height', [32, 64])
def test_heart_animation_pulses_and_stays_on_screen(height):
    oled = OLED(height)  # Its fill_rect asserts every pixel is inside the screen
    sizes = []
    rects = []
    oled.fill_rect = lambda x, y, w, h, c: (OLED.fill_rect(oled, x, y, w, h, c), rects.append(w))
    oled.show = lambda: (sizes.append(rects[-1] if rects else None), rects.clear())
    display, acks = Display(oled), []
    display.enqueue(heart())
    for now in range(0, HEART_FRAMES*HEART_STEP+1, 50):
        display.tick(now, acks.append)
    frames = sizes[:HEART_FRAMES]
    assert len(set(frames)) == 2  # Alternates between two sizes
    assert frames[0] < frames[1]
    assert acks == ["h1"]
    assert sizes[-1] is None  # Back to the idle screen, which draws no rectangles


def test_heart_and_text_share_queue():
    display, acks = Display(OLED()), []
    display.enqueue(heart())
    display.enqueue(message())
    for now in range(0, 20001, 50):
        display.tick(now, acks.append)
    assert acks == ["h1", "m1"]
    assert display.enqueue(heart()) == "displayed"


def test_no_heart_receipt_on_failed_show():
    oled = OLED()
    def failed():
        raise OSError("I2C failed")
    oled.show = failed
    display, acks = Display(oled), []
    display.enqueue(heart())
    with pytest.raises(OSError):
        display.tick(0, acks.append)
    assert not acks


class LegacyOLED:
    """Teaching driver exposes pixel(), but not fill_rect()."""
    def __init__(self, height):
        self.height = height
        self.pixels = set()
        self.frames = []
    def fill(self, color):
        self.pixels.clear()
    def text(self, text, x, y):
        pass
    def pixel(self, x, y, color):
        assert 0 <= x < 128 and 0 <= y < self.height
        assert color == 1
        self.pixels.add((x, y))
    def show(self):
        self.frames.append(set(self.pixels))


@pytest.mark.parametrize('height', [32, 64])
def test_legacy_driver_heart_pixels_and_receipt(height):
    from firmware.display_manager import HEART
    oled = LegacyOLED(height)
    display, acks = Display(oled), []
    display.enqueue(heart())
    for now in range(0, HEART_FRAMES*HEART_STEP+1, 50):
        display.tick(now, acks.append)
    for index, actual in enumerate(oled.frames[:HEART_FRAMES]):
        big = min(6, (height-8)//7)
        scale = big if index % 2 else big-1
        x0, y0 = (128-8*scale)//2, 8+(height-8-7*scale)//2
        expected = {(x0+col*scale+dx, y0+row*scale+dy)
                    for row, bits in enumerate(HEART) for col in range(8)
                    if bits & (0x80 >> col)
                    for dx in range(scale) for dy in range(scale)}
        assert actual == expected
    assert acks == ['h1']
    assert not oled.frames[-1]
