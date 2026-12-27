import sys
import os
import time
import threading
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtWebEngineWidgets import QWebEngineView

# Uvozimo tvoju Flask aplikaciju
from app import app

def run_flask():
    """Pokreće Flask server u posebnom pozadinskom thread-u."""
    # Isključujemo reloader da ne bi duplirao PyQt prozor
    app.run(host="0.0.0.0", port=5001, debug=False, use_reloader=False)

class JarvisApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("J.A.R.V.I.S. Trading Interface")
        
        # Podešavanje dimenzija prozora (prilagođeno tvom dizajnu)
        self.resize(1150, 850)
        
        # Kreiramo WebEngineView koji renderuje HTML/CSS/JS
        self.browser = QWebEngineView()
        
        # Mala pauza da se Flask server sigurno podigne pre nego što ga učitamo
        time.sleep(1)
        self.browser.setUrl(QUrl("http://localhost:5001"))
        
        self.setCentralWidget(self.browser)

if __name__ == "__main__":
    # 1. Pokrećemo Flask u pozadini
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    # 2. Pokrećemo PyQt6 Desktop aplikaciju
    qt_app = QApplication(sys.argv)
    window = JarvisApp()
    window.show()
    
    sys.exit(qt_app.exec())