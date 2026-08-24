from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QSizeGrip, QLabel, QSizePolicy
from PyQt6.QtCore import Qt, QRect, pyqtSignal, QPoint
from config import config
from PyQt6.QtGui import QPainter, QColor, QPen

class CaptureAreaWidget(QWidget):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(250, 208, 44), 2, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        
        rect = self.rect().adjusted(1, 1, -2, -2)
        painter.drawRect(rect)
        
        painter.setBrush(QColor(250, 208, 44, 30))
        painter.drawRect(rect)

class CaptureFrame(QWidget):
    area_confirmed = pyqtSignal(QRect)

    def __init__(self, current_roi: QRect = None):
        super().__init__()
        
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        if current_roi and current_roi.isValid():
            # Offset by exactly 30px to account for the top bar so it doesn't drift
            self.setGeometry(current_roi.x(), current_roi.y() - 35, current_roi.width(), current_roi.height() + 35)
        else:
            self.setGeometry(100, 100, 400, 240)
            
        self.setMinimumSize(100, 80)
        self.old_pos = None

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # --- Top Control Bar ---
        self.top_bar = QWidget()
        self.top_bar.setObjectName("top_bar")
        self.top_bar.setFixedHeight(38)
        self.top_bar.setStyleSheet("""
            #top_bar {
                background-color: rgba(24, 24, 24, 240);
                border: 1px solid #3E3E3E;
                border-radius: 6px 6px 0 0;
            }
        """ + config.GLOBAL_STYLE)
        top_layout = QHBoxLayout(self.top_bar)
        top_layout.setContentsMargins(10, 0, 10, 0)
        top_layout.setSpacing(6)
        
        lbl_info = QLabel("Drag here to move")
        lbl_info.setStyleSheet("color: #AAAAAA; border: none; background: transparent; font-size: 12px; font-weight: bold;")
        
        btn_confirm = QPushButton("Confirm")
        btn_confirm.setFixedHeight(26)
        btn_confirm.clicked.connect(self.confirm)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setFixedHeight(26)
        btn_cancel.clicked.connect(self.close)
        
        top_layout.addWidget(lbl_info)
        top_layout.addStretch()
        top_layout.addWidget(btn_confirm)
        top_layout.addWidget(btn_cancel)
        
        layout.addWidget(self.top_bar)
        
        # --- Capture Area ---
        self.capture_area = CaptureAreaWidget()
        layout.addWidget(self.capture_area, 1) # Give it stretch factor 1 so it fills the rest
        
        # Resize Grip (inside capture area)
        bottom_layout = QHBoxLayout(self.capture_area)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.addStretch()
        self.size_grip = QSizeGrip(self)
        bottom_layout.addWidget(self.size_grip, 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)

    # Removed paintEvent from CaptureFrame since it's now in CaptureAreaWidget

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # ONLY allow dragging if clicking on the top_bar
            if self.top_bar.geometry().contains(event.pos()):
                self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.old_pos is not None:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.pos() + delta)
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = None

    def confirm(self):
        # Calculate real global geometry of the capture_area
        global_pos = self.capture_area.mapToGlobal(QPoint(0, 0))
        real_roi = QRect(global_pos.x(), global_pos.y(), self.capture_area.width(), self.capture_area.height())
        self.area_confirmed.emit(real_roi)
        self.close()
