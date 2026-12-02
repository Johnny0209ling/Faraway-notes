import pytest
from server.app import create_app
from server.config import Settings
from server.weather import WeatherService, summary
from firmware.display_manager import Display
from firmware import weather_client
from tests.test_api import Bus
from tests.test_firmware import OLED, message


def sample(temperature=12.34, humidity=65, code=3):
    return {"current": {"temperature_2m": temperature, "relative_humidity_2m": humidity,
                        "weather_code": code}}


class Upstream:
    """Fake Open-Meteo: counts calls and can be switched to fail."""
    def __init__(self):
        self.calls = 0
        self.down = False
    def __call__(self):
        self.calls += 1
        if self.down:
            raise OSError("network down")
        return sample()


class Clock:
    def __init__(self):
        self.now = 0.0
    def __call__(self):
        return self.now


@pytest.fixture
def weather(tmp_path):
    s = Settings(database=str(tmp_path/'test.db'), token='a'*32)
    upstream, clock = Upstream(), Clock()
    service = WeatherService(s, upstream, clock)
    app = create_app(s, Bus, False, weather=service)
    return app.test_client(), {'Authorization':'Bearer '+s.token}, upstream, clock


def test_weather_is_cached(weather):
    client, headers, upstream, clock = weather
    r = client.get('/api/device/weather', headers=headers)
    assert r.status_code == 200
    assert r.json['city'] == 'Shanghai' and r.json['temperature'] == 12.3
    assert r.json['summary'] == 'Overcast' and r.json['stale'] is False
    clock.now = 1199
    client.get('/api/device/weather', headers=headers)
    assert upstream.calls == 1
    clock.now = 1200
    client.get('/api/device/weather', headers=headers)
    assert upstream.calls == 2


def test_weather_failure_falls_back_to_stale_cache(weather):
    client, headers, upstream, clock = weather
    client.get('/api/device/weather', headers=headers)
    upstream.down = True
    clock.now = 1300
    r = client.get('/api/device/weather', headers=headers)
    assert r.status_code == 200 and r.json['stale'] is True
    # A failed fetch waits 60 seconds before trying the upstream API again.
    client.get('/api/device/weather', headers=headers)
    assert upstream.calls == 2


def test_weather_unavailable_without_cache(weather):
    client, headers, upstream, clock = weather
    upstream.down = True
    r = client.get('/api/device/weather', headers=headers)
    assert r.status_code == 503 and r.json['error']['code'] == 'WEATHER_UNAVAILABLE'


def test_weather_requires_token(weather):
    client, headers, upstream, clock = weather
    assert client.get('/api/device/weather').status_code == 401
    assert upstream.calls == 0


@pytest.mark.parametrize('bad', [sample(temperature='hot'), sample(humidity=None),
                                 sample(code=True), {}, {'current': None}])
def test_invalid_upstream_data_is_rejected(tmp_path, bad):
    s = Settings(database=str(tmp_path/'test.db'), token='a'*32)
    assert WeatherService(s, lambda: bad).get() is None


@pytest.mark.parametrize('kwargs', [{'city':''}, {'city':'上海'}, {'city':'x'*17},
                                    {'latitude':91.0}, {'weather_ttl':60}])
def test_invalid_weather_settings(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


def test_summary_codes():
    assert summary(0) == 'Clear' and summary(63) == 'Rain' and summary(95) == 'Thunder'
    assert summary(1000) == 'Unknown'


def test_device_weather_lines():
    data = {'city':'Shanghai', 'temperature':12.3, 'humidity':65, 'summary':'Overcast', 'stale':False}
    assert weather_client.lines(data) == ['Shanghai', '12.3C H65%', 'Overcast', 'Waiting...']
    assert weather_client.lines(dict(data, stale=True))[3] == 'Waiting (old)'
    assert all(len(line) <= 16 for line in weather_client.lines(dict(data, temperature=-40.0, humidity=100)))
    for bad in (None, dict(data, city='上海'), dict(data, humidity=101), dict(data, temperature=None)):
        with pytest.raises(ValueError):
            weather_client.lines(bad)


@pytest.mark.parametrize('height', [32, 64])
def test_idle_screen_shows_weather_after_message(height):
    oled = OLED(height)
    drawn = []
    oled.text = lambda text, x, y: drawn.append(text)
    display = Display(oled)
    display.show_weather(['Shanghai', '12.3C H65%', 'Overcast', 'Waiting...'])
    assert drawn == ['Shanghai', '12.3C H65%', 'Overcast', 'Waiting...']
    display.enqueue(message())
    for now in range(0, 12001, 50):
        display.tick(now, lambda mid: None)
    assert drawn[-4:] == ['Shanghai', '12.3C H65%', 'Overcast', 'Waiting...']


def test_weather_does_not_interrupt_message():
    oled = OLED()
    display = Display(oled)
    display.enqueue(message())
    display.tick(0, lambda mid: None)
    shows = oled.shows
    display.show_weather(['Shanghai'])
    assert oled.shows == shows
