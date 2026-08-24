import os
import json
from dataclasses import dataclass

@dataclass
class AppConfig:
    # Shortcuts
    SHORTCUT_CAPTURE = "F10"
    SHORTCUT_DEEP_TRANSLATE = "F11"
    SHORTCUT_LOCK_OVERLAY = "F8"

    # Window Geometry Defaults (x, y, width, height)
    WINDOW_GEOMETRY = (100, 400, 600, 100)
    WINDOW_OPACITY = 100  # Percentage 10 to 100

    # ROI Defaults (x, y, width, height)
    DEFAULT_ROI = (100, 100, 800, 200)

    # Settings not used anymore but kept to avoid breaking stuff
    CAPTURE_INTERVAL_MS = 150

    # Overlay Style
    OVERLAY_FONT_SIZE = 24
    FONT_FAMILY = "Consolas"
    ALIGNMENT = "Left"
    VERTICAL_ALIGNMENT = "Top"
    OVERLAY_FONT_COLOR = "#FFFFFF"
    OVERLAY_BG_COLOR = "rgba(20, 20, 20, 220)"
    
    @property
    def OVERLAY_CSS(self):
        return f"""
        QLabel {{
            color: {self.OVERLAY_FONT_COLOR};
            background-color: {self.OVERLAY_BG_COLOR};
            border-radius: 0px;
            border-left: 5px solid #FAD02C;
            padding: 10px 15px;
            font-family: '{self.FONT_FAMILY}', 'Segoe UI', monospace;
            font-weight: bold;
        }}
        """
    
    # Translation Engine
    SOURCE_LANG = 'en'
    TARGET_LANG = 'th'

    # OCR Engine
    OCR_PROVIDER = "CPU" # Options: "CPU", "GPU (DirectML)", "GPU (CUDA)"
    
    # Global UI Theme (Uniform Dark Theme - No Hover)
    GLOBAL_STYLE = """
    QWidget {
        background-color: #141414;
        color: #FFFFFF;
        font-family: 'Segoe UI', 'Consolas', monospace;
    }
    QPushButton {
        background-color: #242424;
        color: #FFFFFF;
        border: 1px solid #3E3E3E;
        padding: 5px 14px;
        font-weight: bold;
        font-size: 12px;
        border-radius: 5px;
    }
    QPushButton:pressed {
        background-color: #1A1A1A;
    }
    QComboBox, QSpinBox, QLineEdit, QFontComboBox {
        background-color: #242424;
        color: #FFFFFF;
        border: 1px solid #3E3E3E;
        padding: 5px 8px;
        border-radius: 5px;
    }
    QComboBox:focus, QLineEdit:focus, QFontComboBox:focus {
        border: 1px solid #FAD02C;
    }
    QGroupBox {
        border: 1px solid #333333;
        border-radius: 6px;
        margin-top: 12px;
        padding-top: 12px;
        font-weight: bold;
        color: #FAD02C;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px;
    }
    QSlider::groove:horizontal {
        border: 1px solid #333333;
        height: 6px;
        background: #242424;
        border-radius: 3px;
    }
    QSlider::sub-page:horizontal {
        background: #FAD02C;
        border-radius: 3px;
    }
    QSlider::handle:horizontal {
        background: #FFFFFF;
        border: 1px solid #FAD02C;
        width: 14px;
        margin-top: -5px;
        margin-bottom: -5px;
        border-radius: 7px;
    }
    """
    
    def save_to_file(self):
        settings = {
            "SHORTCUT_CAPTURE": self.SHORTCUT_CAPTURE,
            "SHORTCUT_DEEP_TRANSLATE": self.SHORTCUT_DEEP_TRANSLATE,
            "SHORTCUT_LOCK_OVERLAY": self.SHORTCUT_LOCK_OVERLAY,
            "WINDOW_GEOMETRY": self.WINDOW_GEOMETRY,
            "WINDOW_OPACITY": self.WINDOW_OPACITY,
            "DEFAULT_ROI": self.DEFAULT_ROI,
            "OVERLAY_FONT_SIZE": self.OVERLAY_FONT_SIZE,
            "FONT_FAMILY": self.FONT_FAMILY,
            "ALIGNMENT": self.ALIGNMENT,
            "VERTICAL_ALIGNMENT": getattr(self, "VERTICAL_ALIGNMENT", "Top"),
            "OCR_PROVIDER": self.OCR_PROVIDER
        }
        try:
            with open("settings.json", "w") as f:
                json.dump(settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def load_from_file(self):
        if os.path.exists("settings.json"):
            try:
                with open("settings.json", "r") as f:
                    settings = json.load(f)
                    for k, v in settings.items():
                        if hasattr(self, k):
                            if k in ["DEFAULT_ROI", "WINDOW_GEOMETRY"] and isinstance(v, list):
                                v = tuple(v)
                            setattr(self, k, v)
            except Exception as e:
                print(f"Error loading settings: {e}")

config = AppConfig()
config.load_from_file()
