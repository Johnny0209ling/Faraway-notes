# 8x7 heart bitmap, one byte per row, most significant bit on the left.
HEART = (0x66, 0xFF, 0xFF, 0xFF, 0x7E, 0x3C, 0x18)
HEART_FRAMES = 12  # Alternate small and large hearts ("pulse")
HEART_STEP = 500   # ms per frame, 6 seconds in total


class Display:
    def __init__(self, oled, diff=lambda a, b: a-b):
        self.oled = oled
        self.diff = diff
        self.active = None
        self.queue = []
        self.seen = []
        self.page = -1
        self.weather = None

    def show_weather(self, lines):
        """Remember weather lines for the idle screen; redraw now if nothing is showing."""
        self.weather = lines
        if self.active is None and not self.queue:
            self.idle()

    def idle(self):
        self.oled.fill(0)
        if self.weather:
            rows = self.oled.height // 8
            for row, line in enumerate(self.weather[:rows]):
                self.oled.text(line, 0, row*8)
        else:
            self.oled.text("FARAWAY NOTES", 0, 0)
            self.oled.text("Waiting...", 0, 16)
        self.oled.show()

    def enqueue(self, message):
        mid = message["message_id"]
        if mid in self.seen:
            return "displayed"
        if (self.active and self.active["message_id"] == mid) or any(m["message_id"] == mid for m in self.queue):
            return "pending"
        if len(self.queue) >= 16:
            return "full"
        self.queue.append(message)
        return "queued"

    def start(self, message, now):
        self.active = message
        self.started = now
        self.page = -1
        if message.get("type") == "heart":
            self.pages = [i % 2 for i in range(HEART_FRAMES)]
            self.step, self.duration = HEART_STEP, HEART_FRAMES*HEART_STEP
        else:
            text = message["payload"]["content"]
            lines = [text[i:i+16] for i in range(0, len(text), 16)]
            rows = self.oled.height // 8 - 1
            self.pages = [lines[i:i+rows] for i in range(0, len(lines), rows)]
            self.step, self.duration = 3000, max(12000, len(self.pages)*3000)

    def fill_rect(self, x, y, width, height, color):
        # Older teaching SSD1306 drivers expose pixel(), not fill_rect().
        native = getattr(self.oled, "fill_rect", None)
        if native is not None:
            native(x, y, width, height, color)
        else:
            for py in range(y, y + height):
                for px in range(x, x + width):
                    self.oled.pixel(px, py, color)

    def heart(self, large):
        # Largest scale that fits below the sender line: 3 on 128x32, 6 on 128x64.
        big = min(6, (self.oled.height-8) // 7)
        scale = big if large else big-1
        x0 = (128 - 8*scale) // 2
        y0 = 8 + (self.oled.height - 8 - 7*scale) // 2
        for row, bits in enumerate(HEART):
            for col in range(8):
                if bits & (0x80 >> col):
                    self.fill_rect(x0+col*scale, y0+row*scale, scale, scale, 1)

    def tick(self, now, ack):
        if self.active is None and self.queue:
            self.start(self.queue.pop(0), now)
        if self.active is None:
            return
        elapsed = self.diff(now, self.started)
        page = min(elapsed // self.step, len(self.pages)-1)
        if page != self.page:
            self.oled.fill(0)
            self.oled.text(self.active["payload"]["sender"], 0, 0)
            if self.active.get("type") == "heart":
                self.heart(self.pages[page])
            else:
                for row, line in enumerate(self.pages[page]):
                    self.oled.text(line, 0, (row+1)*8)
            self.oled.show()  # Never acknowledge before successful hardware write
            self.page = page
        if elapsed >= self.duration:
            mid = self.active["message_id"]
            self.seen.append(mid)
            self.seen = self.seen[-64:]
            self.active = None
            ack(mid)
            self.idle()
