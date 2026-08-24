from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, 
                             QPushButton, QFontComboBox, QLineEdit, QFormLayout, QGroupBox, QSlider)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QKeyEvent
from config import config

class ShortcutRecorderLineEdit(QLineEdit):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setPlaceholderText("Press any key to record...")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        
    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.selectAll()
        
    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key in (Qt.Key.Key_Control.value, Qt.Key.Key_Shift.value, Qt.Key.Key_Alt.value, Qt.Key.Key_Meta.value,
                   Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta):
            event.accept()
            return
            
        if key in (Qt.Key.Key_Backspace.value, Qt.Key.Key_Delete.value,
                   Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            self.clear()
            event.accept()
            return
            
        if key in (Qt.Key.Key_Escape.value, Qt.Key.Key_Escape):
            self.clearFocus()
            event.accept()
            return

        key_comb = key.value if hasattr(key, 'value') else int(key)
        modifiers = event.modifiers()
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            key_comb |= Qt.KeyboardModifier.ControlModifier.value
        if modifiers & Qt.KeyboardModifier.AltModifier:
            key_comb |= Qt.KeyboardModifier.AltModifier.value
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            key_comb |= Qt.KeyboardModifier.ShiftModifier.value
            
        key_str = QKeySequence(key_comb).toString()
        if key_str:
            self.setText(key_str)
            self.clearFocus()
        event.accept()

class SettingsDialog(QDialog):
    settings_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("settings_dialog")
        self.setWindowTitle("Subtitle Settings")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog#settings_dialog {
                background-color: #141414;
                border: 1px solid #3E3E3E;
                border-radius: 8px;
            }
        """ + config.GLOBAL_STYLE)
        self.old_pos = None
        self.init_ui()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if hasattr(self, 'old_pos') and self.old_pos is not None:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.pos() + delta)
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = None

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        # Auto-size dialog to fit contents
        layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)
        
        title = QLabel("Settings")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #FAD02C; margin-bottom: 5px;")
        layout.addWidget(title)
        
        # Shortcuts
        group_shortcut = QGroupBox("Shortcuts")
        form_shortcut = QFormLayout(group_shortcut)
        
        self.input_shortcut_capture = ShortcutRecorderLineEdit(config.SHORTCUT_CAPTURE)
        form_shortcut.addRow("Capture & Translate:", self.input_shortcut_capture)
        
        self.input_shortcut_deep_translate = ShortcutRecorderLineEdit(config.SHORTCUT_DEEP_TRANSLATE)
        form_shortcut.addRow("Deep Translate (Google):", self.input_shortcut_deep_translate)
        
        self.input_shortcut_lock = ShortcutRecorderLineEdit(config.SHORTCUT_LOCK_OVERLAY)
        form_shortcut.addRow("Lock Overlay:", self.input_shortcut_lock)
        
        layout.addWidget(group_shortcut)

        # Translation & OCR
        group_engine = QGroupBox("Engine Settings")
        form_engine = QFormLayout(group_engine)
        
        self.combo_ocr = QComboBox()
        self.combo_ocr.addItems(["CPU", "GPU (DirectML)", "GPU (CUDA)"])
        self.combo_ocr.setCurrentText(config.OCR_PROVIDER)
        form_engine.addRow("OCR Provider:", self.combo_ocr)
        
        layout.addWidget(group_engine)
        
        # UI Settings
        group_ui = QGroupBox("UI Settings")
        form_ui = QFormLayout(group_ui)
        
        self.input_font_size = QLineEdit(str(config.OVERLAY_FONT_SIZE))
        form_ui.addRow("Font Size (px):", self.input_font_size)
        
        self.combo_font = QFontComboBox()
        self.combo_font.setCurrentText(getattr(config, "FONT_FAMILY", "Consolas"))
        form_ui.addRow("Font Family:", self.combo_font)
        
        self.combo_align = QComboBox()
        self.combo_align.addItems(["Left", "Center", "Right"])
        self.combo_align.setCurrentText(getattr(config, "ALIGNMENT", "Left"))
        form_ui.addRow("Text Alignment:", self.combo_align)
        
        self.combo_valign = QComboBox()
        self.combo_valign.addItems(["Top", "Center", "Bottom"])
        self.combo_valign.setCurrentText(getattr(config, "VERTICAL_ALIGNMENT", "Top"))
        form_ui.addRow("Vertical Alignment:", self.combo_valign)
        
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(10, 100)
        self.slider_opacity.setValue(config.WINDOW_OPACITY)
        self.lbl_opacity = QLabel(f"{config.WINDOW_OPACITY}%")
        self.slider_opacity.valueChanged.connect(lambda v: self.lbl_opacity.setText(f"{v}%"))
        
        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(self.slider_opacity)
        opacity_layout.addWidget(self.lbl_opacity)
        form_ui.addRow("Window Opacity:", opacity_layout)
        
        layout.addWidget(group_ui)
        
        layout.addStretch()
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setFixedHeight(28)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        btn_save = QPushButton("Save")
        btn_save.setFixedHeight(28)
        btn_save.clicked.connect(self.save_settings)
        btn_layout.addWidget(btn_save)
        
        layout.addLayout(btn_layout)

    def save_settings(self):
        try:
            config.SHORTCUT_CAPTURE = self.input_shortcut_capture.text()
            config.SHORTCUT_DEEP_TRANSLATE = self.input_shortcut_deep_translate.text()
            config.SHORTCUT_LOCK_OVERLAY = self.input_shortcut_lock.text()
            
            config.OCR_PROVIDER = self.combo_ocr.currentText()
            
            config.OVERLAY_FONT_SIZE = int(self.input_font_size.text())
            config.FONT_FAMILY = self.combo_font.currentText()
            config.ALIGNMENT = self.combo_align.currentText()
            config.VERTICAL_ALIGNMENT = self.combo_valign.currentText()
            config.WINDOW_OPACITY = self.slider_opacity.value()
            
            config.save_to_file()
            self.settings_changed.emit()
            self.accept()
        except ValueError:
            pass
