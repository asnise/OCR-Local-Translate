from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QSizeGrip, QSizePolicy, QMessageBox,
    QStackedWidget
)
from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal, QTimer
import keyboard
from engine.capture import CaptureThread
from config import config
from ui.capture_frame import CaptureFrame
from ui.settings_dialog import SettingsDialog
from ui.ghost_loader import GhostLoaderWidget

class MainWindow(QMainWindow):
    sig_capture = pyqtSignal()
    sig_deep_translate = pyqtSignal()
    sig_toggle_lock = pyqtSignal()

    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Game Subtitle Display")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Initial display position
        if config.WINDOW_GEOMETRY:
            self.setGeometry(*config.WINDOW_GEOMETRY)
        else:
            self.setGeometry(100, 400, 600, 100)
            
        self.setMinimumSize(250, 80)
        
        self.save_timer = QTimer()
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self.save_geometry)
        
        self.is_running = False
        self.capture_thread = None
        self.capture_roi = None  # The QRect to capture from screen
        
        if config.DEFAULT_ROI:
            self.capture_roi = QRect(*config.DEFAULT_ROI)
            
        self.old_pos = None
        self.is_locked = False
        self.last_ocr_text = ""
        
        self.translation_engine = None # Initialize inside first capture if needed or just use thread
        
        self.sig_capture.connect(self.do_capture)
        self.sig_deep_translate.connect(self.do_deep_translate)
        self.sig_toggle_lock.connect(self.toggle_lock)
        
        self.setup_hotkeys()
        self.init_ui()
        
        # Start capture thread (it waits for manual trigger)
        self.capture_thread = CaptureThread(self.capture_roi)
        self.capture_thread.subtitle_ready.connect(self.on_subtitle_ready)
        self.capture_thread.progress_update.connect(self.on_progress_update)
        self.capture_thread.start()

    def setup_hotkeys(self):
        try:
            keyboard.unhook_all()
        except:
            pass
        
        try:
            if config.SHORTCUT_CAPTURE:
                keyboard.add_hotkey(config.SHORTCUT_CAPTURE, self.sig_capture.emit)
            if config.SHORTCUT_DEEP_TRANSLATE:
                keyboard.add_hotkey(config.SHORTCUT_DEEP_TRANSLATE, self.sig_deep_translate.emit)
            if config.SHORTCUT_LOCK_OVERLAY:
                keyboard.add_hotkey(config.SHORTCUT_LOCK_OVERLAY, self.sig_toggle_lock.emit)
        except Exception as e:
            print(f"[Hotkeys] Failed to register hotkeys: {e}")

    def show_loading(self):
        self.ghost_loader.start()
        self.subtitle_stack.setCurrentWidget(self.ghost_loader)

    def hide_loading(self):
        self.ghost_loader.stop()
        self.subtitle_stack.setCurrentWidget(self.lbl_subtitle)

    def do_capture(self):
        if self.capture_thread:
            self.show_loading()
            self.capture_thread.trigger_capture()

    def do_deep_translate(self):
        if not self.last_ocr_text:
            return
            
        self.show_loading()
        from engine.translator import TranslationEngine
        if not self.translation_engine:
            self.translation_engine = TranslationEngine()
            
        translated = self.translation_engine.translate_google(self.last_ocr_text)
        self.on_subtitle_ready(self.last_ocr_text, translated)

    def toggle_lock(self):
        self.is_locked = not self.is_locked
        
        if self.is_locked:
            self.top_bar.hide()
            self.size_grip.hide()
        else:
            self.top_bar.show()
            self.size_grip.show()

    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # --- Minimal Control Bar ---
        self.top_bar = QWidget()
        # Flat dark background for top bar
        self.top_bar.setStyleSheet("background-color: rgba(20, 20, 20, 220);")
        top_layout = QHBoxLayout(self.top_bar)
        top_layout.setContentsMargins(5, 5, 5, 5)
        top_layout.setSpacing(5)
        
        # We inject the global style so buttons match
        self.top_bar.setStyleSheet(self.top_bar.styleSheet() + config.GLOBAL_STYLE)
        
        self.btn_camera = QPushButton("Select Zone")
        self.btn_settings = QPushButton("Settings")
        
        self.btn_capture = QPushButton(f"Capture ({config.SHORTCUT_CAPTURE})")
        self.btn_capture.setProperty("class", "accent")
        
        self.btn_deep_translate = QPushButton(f"Google ({config.SHORTCUT_DEEP_TRANSLATE})")
        
        self.btn_close = QPushButton("Exit")
        
        self.btn_camera.clicked.connect(self.open_capture_frame)
        self.btn_settings.clicked.connect(self.open_settings)
        self.btn_capture.clicked.connect(self.sig_capture.emit)
        self.btn_deep_translate.clicked.connect(self.sig_deep_translate.emit)
        self.btn_close.clicked.connect(self.close)
        
        top_layout.addWidget(self.btn_camera)
        top_layout.addWidget(self.btn_capture)
        top_layout.addWidget(self.btn_deep_translate)
        top_layout.addWidget(self.btn_settings)
        top_layout.addStretch()
        top_layout.addWidget(self.btn_close)
        
        layout.addWidget(self.top_bar)
        
        # --- Subtitle & Ghost Loader Area ---
        self.subtitle_stack = QStackedWidget()
        self.subtitle_stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        self.lbl_subtitle = QLabel(f"1. Click 'Select Zone' to set capture area.\n2. Press {config.SHORTCUT_CAPTURE} to translate!")
        self.lbl_subtitle.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.apply_subtitle_style()
        
        self.ghost_loader = GhostLoaderWidget()
        
        self.subtitle_stack.addWidget(self.lbl_subtitle)
        self.subtitle_stack.addWidget(self.ghost_loader)
        
        layout.addWidget(self.subtitle_stack)
        
        # --- Resize Grip ---
        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()
        self.size_grip = QSizeGrip(self)
        bottom_layout.addWidget(self.size_grip, 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        layout.addLayout(bottom_layout)

    def apply_subtitle_style(self):
        font = self.lbl_subtitle.font()
        font.setPointSize(config.OVERLAY_FONT_SIZE)
        self.lbl_subtitle.setFont(font)
        self.lbl_subtitle.setStyleSheet(config.OVERLAY_CSS)
        
        align_text = getattr(config, "ALIGNMENT", "Left")
        valign_text = getattr(config, "VERTICAL_ALIGNMENT", "Top")
        
        halign_flag = Qt.AlignmentFlag.AlignLeft
        if align_text == "Center":
            halign_flag = Qt.AlignmentFlag.AlignHCenter
        elif align_text == "Right":
            halign_flag = Qt.AlignmentFlag.AlignRight
            
        valign_flag = Qt.AlignmentFlag.AlignTop
        if valign_text == "Center":
            valign_flag = Qt.AlignmentFlag.AlignVCenter
        elif valign_text == "Bottom":
            valign_flag = Qt.AlignmentFlag.AlignBottom
            
        self.lbl_subtitle.setAlignment(halign_flag | valign_flag)
            
        opacity_val = getattr(config, "WINDOW_OPACITY", 100) / 100.0
        self.setWindowOpacity(opacity_val)
        
        if hasattr(self, 'ghost_loader'):
            self.ghost_loader.update()

    # --- Mouse Events for Dragging Overlay ---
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
            self.save_timer.start(500)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.save_timer.start(500)

    def save_geometry(self):
        config.WINDOW_GEOMETRY = (self.x(), self.y(), self.width(), self.height())
        config.save_to_file()

    # --- Popups and Interactions ---
    def open_capture_frame(self):
        self.capture_frame = CaptureFrame(self.capture_roi)
        self.capture_frame.area_confirmed.connect(self.on_capture_area_confirmed)
        self.capture_frame.show()

    def on_capture_area_confirmed(self, rect: QRect):
        self.capture_roi = rect
        config.DEFAULT_ROI = (rect.x(), rect.y(), rect.width(), rect.height())
        config.save_to_file()
        if self.capture_thread:
            self.capture_thread.set_roi(rect)
        self.hide_loading()
        self.lbl_subtitle.setText(f"Zone set: {rect.width()}x{rect.height()}. Press {config.SHORTCUT_CAPTURE} to capture.")

    def open_settings(self):
        self.settings_dialog = SettingsDialog(self)
        self.settings_dialog.settings_changed.connect(self.apply_subtitle_style)
        self.settings_dialog.settings_changed.connect(self.setup_hotkeys)
        
        # Update button texts on save
        self.settings_dialog.settings_changed.connect(
            lambda: self.btn_capture.setText(f"Capture ({config.SHORTCUT_CAPTURE})")
        )
        self.settings_dialog.settings_changed.connect(
            lambda: self.btn_deep_translate.setText(f"Google ({config.SHORTCUT_DEEP_TRANSLATE})")
        )
        
        self.settings_dialog.show()

    def on_progress_update(self, percent: int, msg: str):
        if percent < 100:
            self.show_loading()
        else:
            self.hide_loading()

    def on_subtitle_ready(self, original_text: str, translated_text: str):
        self.hide_loading()
        if original_text:
            self.last_ocr_text = original_text
        if translated_text:
            self.lbl_subtitle.setText(translated_text)

    def closeEvent(self, event):
        if self.capture_thread:
            self.capture_thread.stop()
        event.accept()
