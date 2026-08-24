import time
import threading
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal, QRect
from engine.ocr import OCREngine
from engine.translator import TranslationEngine
from config import config

class CaptureThread(QThread):
    # Signals to communicate with the main GUI thread
    subtitle_ready = pyqtSignal(str, str)  # original_text, translated_text
    error_occurred = pyqtSignal(str)
    progress_update = pyqtSignal(int, str) # percent, status_text

    def __init__(self, roi: QRect):
        super().__init__()
        self.roi = roi
        self.running = True
        self.manual_trigger = threading.Event()
        self.is_refresh = False
        self.last_img = None
        
        self.ocr_engine = OCREngine(provider=config.OCR_PROVIDER)
        self.translation_engine = TranslationEngine()
        
        # Screen capture setup (BetterCam with fallback to mss)
        self.camera = None
        self.mss_sct = None
        
        self._setup_capture()

    def _setup_capture(self):
        try:
            import mss
            self.mss_sct = mss.mss()
        except Exception as e:
            print(f"Failed to initialize mss: {e}")

        try:
            import bettercam
            # Try to initialize BetterCam (Desktop Duplication API)
            self.camera = bettercam.create(output_color="BGR")
            print("Successfully initialized BetterCam.")
        except Exception as e:
            print(f"BetterCam failed to initialize, falling back to mss only: {e}")

    def set_roi(self, roi: QRect):
        self.roi = roi

    def grab_screen_mss(self) -> np.ndarray:
        monitor = {
            "top": self.roi.y(),
            "left": self.roi.x(),
            "width": self.roi.width(),
            "height": self.roi.height()
        }
        # mss returns BGRA, convert to BGR using numpy slicing to avoid heavy opencv calls if possible
        # or we just let it be, but rapidocr usually likes BGR
        sct_img = self.mss_sct.grab(monitor)
        img = np.array(sct_img)[:, :, :3] # Keep BGR
        return img

    def grab_screen_bettercam(self) -> np.ndarray | None:
        # bettercam captures full screen (usually) or a region
        # using region=(left, top, right, bottom)
        region = (
            self.roi.x(),
            self.roi.y(),
            self.roi.x() + self.roi.width(),
            self.roi.y() + self.roi.height()
        )
        frame = self.camera.grab(region=region)
        return frame

    def run(self):
        self.running = True
        while self.running:
            # Wait for manual trigger
            if self.manual_trigger.wait(timeout=0.1):
                self.manual_trigger.clear()
                self.capture_single_frame()

    def trigger_capture(self):
        self.manual_trigger.set()

    def capture_single_frame(self):
        img = None
        self.progress_update.emit(20, "Capturing screen...")
        try:
            if self.camera:
                # Flush BetterCam buffer
                latest_valid = None
                while True:
                    temp = self.grab_screen_bettercam()
                    if temp is None:
                        break
                    latest_valid = temp
                
                img = latest_valid
                if img is None and self.mss_sct:
                    img = self.grab_screen_mss()
            elif self.mss_sct:
                img = self.grab_screen_mss()
            else:
                self.error_occurred.emit("No screen capture method available.")
                return
            self.last_img = img
            
            # Save to disk for debugging
            if img is not None:
                import cv2
                cv2.imwrite("latest_capture.jpg", img)
                
        except Exception as e:
            print(f"[Capture] Error: {e}")
            self.error_occurred.emit(f"Capture error: {e}")
            return

        if img is not None:
            print(f"[Capture] Success: {img.shape}")
            self.progress_update.emit(50, "Running OCR...")
            
            # Always OCR since it's manual
            self.ocr_engine.last_hash = "" 
            text = self.ocr_engine.process_image(img)
            
            if text:
                print(f"[OCR] Found text: {text[:50]}...")
                self.progress_update.emit(80, "Translating...")
                translated = self.translation_engine.translate_local(text)
                self.subtitle_ready.emit(text, translated)
            else:
                print("[OCR] No text found in frame.")
                self.progress_update.emit(100, "No text found.")
        else:
            print("[Capture] Failed to grab frame.")
            self.progress_update.emit(100, "Failed to capture image.")

    def stop(self):
        self.running = False
        self.wait()
