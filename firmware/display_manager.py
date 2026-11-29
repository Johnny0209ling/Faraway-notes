class Display:
    def __init__(self, oled, diff=lambda a, b: a-b):
        self.oled = oled
        self.diff = diff
        self.active = None
        self.queue = []
        self.seen = []
        self.page = -1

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

    def tick(self, now, ack):
        if self.active is None and self.queue:
            self.active = self.queue.pop(0)
            text = self.active["payload"]["content"]
            lines = [text[i:i+16] for i in range(0, len(text), 16)]
            rows = self.oled.height // 8 - 1
            self.pages = [lines[i:i+rows] for i in range(0, len(lines), rows)]
            self.started = now
            self.page = -1
        if self.active is None:
            return
        elapsed = self.diff(now, self.started)
        page = min(elapsed // 3000, len(self.pages)-1)
        if page != self.page:
            self.oled.fill(0)
            self.oled.text(self.active["payload"]["sender"], 0, 0)
            for row, line in enumerate(self.pages[page]):
                self.oled.text(line, 0, (row+1)*8)
            self.oled.show()  # Never acknowledge before successful hardware write
            self.page = page
        if elapsed >= max(12000, len(self.pages)*3000):
            mid = self.active["message_id"]
            self.seen.append(mid)
            self.seen = self.seen[-64:]
            self.active = None
            ack(mid)
            self.oled.fill(0)
            self.oled.text("FARAWAY NOTES", 0, 0)
            self.oled.text("Waiting...", 0, 16)
            self.oled.show()
