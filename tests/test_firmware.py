import json
import pytest
from firmware.message_handler import parse
from firmware.display_manager import Display


def message(content="Hello!"):
    return {"message_id":"m1", "type":"text", "created_at":"2026-11-23T00:00:00Z",
            "payload":{"sender":"Friend", "content":content}}


class OLED:
    def __init__(self, height=32):
        self.height = height
        self.shows = 0
    def fill(self, value):
        pass
    def text(self, text, x, y):
        assert len(text) <= 16 and 0 <= y <= self.height-8
    def fill_rect(self, x, y, w, h, color):
        assert 0 <= x and x+w <= 128 and 0 <= y and y+h <= self.height
    def show(self):
        self.shows += 1


@pytest.mark.parametrize("height", [32, 64])
def test_pages_and_receipt(height):
    oled = OLED(height)
    display = Display(oled)
    acks = []
    display.enqueue(parse(json.dumps(message("A"*100))))
    for now in range(0, 12001, 50):
        display.tick(now, acks.append)
    assert acks == ["m1"]
    assert oled.shows >= 2
    assert display.enqueue(message()) == "displayed"


@pytest.mark.parametrize("raw", ['{}', '[]', 'null', '{', json.dumps(message("你好")), json.dumps(message("a"*101))])
def test_invalid(raw):
    with pytest.raises((ValueError, TypeError)):
        parse(raw)


def test_no_receipt_on_failed_show():
    oled = OLED()
    def failed():
        raise OSError("I2C failed")
    oled.show = failed
    display = Display(oled)
    display.enqueue(message())
    acks = []
    with pytest.raises(OSError):
        display.tick(0, acks.append)
    assert not acks


def test_self_test_missing_address_and_resolution(monkeypatch):
    import sys
    from types import SimpleNamespace
    from firmware.self_test import create_display
    monkeypatch.setitem(sys.modules, 'machine', SimpleNamespace(Pin=lambda x:x,
        I2C=lambda *a,**kw:SimpleNamespace(scan=lambda:[0x50])))
    monkeypatch.setitem(sys.modules, 'ssd1306', SimpleNamespace(SSD1306_I2C=lambda *a,**kw:OLED()))
    config=SimpleNamespace(OLED_HEIGHT=32,SCL=4,SDA=5,OLED_ADDRESS=0x3c)
    with pytest.raises(OSError):
        create_display(config)
    config.OLED_HEIGHT=48
    with pytest.raises(ValueError):
        create_display(config)
