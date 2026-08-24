from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtGui import QPainter, QColor, QLinearGradient, QBrush
from PyQt6.QtCore import Qt, QTimer, QRectF
from config import config

class GhostLoaderWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.phase = -0.4
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def start(self):
        self.phase = -0.4
        if not self.timer.isActive():
            self.timer.start(25)
        self.update()

    def stop(self):
        if self.timer.isActive():
            self.timer.stop()
        self.update()

    def _tick(self):
        self.phase += 0.025
        if self.phase > 1.4:
            self.phase = -0.4
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return

        bg_color = QColor(20, 20, 20, 220)
        painter.fillRect(self.rect(), bg_color)
        painter.fillRect(0, 0, 5, h, QColor(250, 208, 44))

        font_size = getattr(config, "OVERLAY_FONT_SIZE", 24)
        bar_height = max(10, min(24, int(font_size * 0.65)))
        spacing = max(6, int(bar_height * 0.55))
        margin_left = 20
        margin_top = 15
        available_width = max(10, w - margin_left - 20)

        align = getattr(config, "ALIGNMENT", "Left")

        bars = [0.85, 0.60, 0.40]
        y = margin_top

        beam_center = self.phase * w
        beam_width = max(80.0, w * 0.35)

        grad = QLinearGradient(beam_center - beam_width, 0, beam_center + beam_width, 0)
        grad.setColorAt(0.0, QColor(255, 255, 255, 20))
        grad.setColorAt(0.5, QColor(250, 208, 44, 95))
        grad.setColorAt(1.0, QColor(255, 255, 255, 20))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(grad))

        for ratio in bars:
            if y + bar_height > h - 10:
                break
            bar_w = available_width * ratio
            if bar_w > 10:
                if align == "Right":
                    x = w - 20 - bar_w
                elif align == "Center":
                    x = margin_left + (available_width - bar_w) / 2
                else:
                    x = margin_left
                painter.drawRoundedRect(QRectF(x, y, bar_w, bar_height), 4, 4)
            y += bar_height + spacing
