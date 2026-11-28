from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QStackedWidget,
    QMessageBox,
)

from ui.hero_page import HeroPage
from ui.editor_page import EditorPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Image Lab")
        self.resize(1200, 750)

        root = QWidget()
        root.setObjectName("mainRoot")  # الخلفية الكحلي من الـ QSS
        self.setCentralWidget(root)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)

        # الصفحات: واحدة بس ظاهرة في المرة
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.hero_page = HeroPage()
        self.editor_page = EditorPage()
        self.stack.addWidget(self.hero_page)  # صفحة 0
        self.stack.addWidget(self.editor_page)  # صفحة 1

        # لما المستخدم يختار صورة في الهيرو -> نفتح صفحة التعديل
        self.hero_page.image_chosen.connect(self.open_editor)

    def open_editor(self, path):
        if self.editor_page.load_image(path):
            self.stack.setCurrentWidget(self.editor_page)
        else:
            QMessageBox.warning(
                self,
                "Image Lab",
                "Couldn't open this file as an image. Try another one.",
            )
