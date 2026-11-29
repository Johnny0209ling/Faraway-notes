def create_display(config):
    from machine import Pin, I2C
    from ssd1306 import SSD1306_I2C
    if config.OLED_HEIGHT not in (32, 64):
        raise ValueError("OLED_HEIGHT must be 32 or 64")
    bus = I2C(0, scl=Pin(config.SCL), sda=Pin(config.SDA), freq=100000)
    found = bus.scan()
    print("I2C scan:", [hex(address) for address in found])
    if config.OLED_ADDRESS not in found:
        raise OSError("Configured OLED missing; check wiring/address/power")
    oled = SSD1306_I2C(128, config.OLED_HEIGHT, bus, addr=config.OLED_ADDRESS)
    oled.fill(0)
    oled.text("FARAWAY NOTES", 0, 0)
    oled.text("OLED ready", 0, 16)
    oled.show()
    return oled


if __name__ == "__main__":
    import config
    create_display(config)
