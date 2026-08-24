import sys
from PyQt6.QtWidgets import QApplication, QSplashScreen
from PyQt6.QtGui import QPixmap, QColor
from PyQt6.QtCore import Qt

def main():
    # Set up PyQt Application
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # Show Loading Splash
    pixmap = QPixmap(400, 100)
    pixmap.fill(QColor("#141414"))
    splash = QSplashScreen(pixmap, Qt.WindowType.WindowStaysOnTopHint)
    splash.showMessage("Loading Argos Offline AI Model...", Qt.AlignmentFlag.AlignCenter, QColor("#FAD02C"))
    splash.show()
    app.processEvents() # Force UI update
    
    # Initialize Argos in RAM
    from engine.translator import TranslationEngine
    TranslationEngine().setup_argos()
    
    # Load Main Window
    from ui.main_window import MainWindow
    window = MainWindow()
    window.show()
    
    splash.finish(window)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
