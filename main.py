import sys
import ctypes
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui.app_icon import make_app_icon
from ui.main_window import MainWindow
from ui.widgets import SplashScreen

BASE_DIR = Path(__file__).resolve().parent
SPLASH_MS = 3000  # مدة شاشة البداية بالمللي ثانية


def main():
    # ويندوز: من غير السطرين دول شريط المهام بيعرض أيقونة بايثون بدل أيقونة البرنامج
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ImageLab.App")

    app = QApplication(sys.argv)
    app.setApplicationName("Image Lab")
    app.setWindowIcon(make_app_icon())  # كل النوافذ (الـ splash والرئيسية) بتاخدها

    # تحميل ملف الشكل (QSS)
    qss = BASE_DIR / "ui" / "style.qss"
    app.setStyleSheet(qss.read_text(encoding="utf-8"))

    window = MainWindow()
    splash = SplashScreen()
    splash.show()

    def start_app():
        window.showMaximized()  # بملء الشاشة
        splash.close()  # الأول نفتح الرئيسية وبعدين نقفل الـ splash

    QTimer.singleShot(SPLASH_MS, start_app)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
