from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QFileDialog,
    QGraphicsOpacityEffect,
)

from ui.widgets import HeroTitle

IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.webp);;All files (*)"


class HeroPage(QWidget):
    image_chosen = Signal(str)  # بتتبعت لما المستخدم يختار صورة (ومعاها المسار)

    def __init__(self, parent=None):
        super().__init__(parent)

        page_layout = QVBoxLayout(self)
        page_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # الهيرو كله جوا widget واحد (عشان الـ fade-in)
        self.hero = QWidget()
        hero_layout = QVBoxLayout(self.hero)
        hero_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.setSpacing(18)
        page_layout.addWidget(self.hero)

        # 1) العنوان
        title = HeroTitle("Welcome to", "Image Lab", pixel_size=48)
        hero_layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignCenter)

        # 2) الجملة اللي بتطلب اختيار الصورة والمكان
        subtitle = QLabel(
            "Choose the image you want to edit, and pick where to load it from."
        )
        subtitle.setObjectName("heroSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.addWidget(subtitle, alignment=Qt.AlignmentFlag.AlignCenter)
        hero_layout.addSpacing(10)

        # 3) كارت فيه زرار الاختيار بس
        card = QFrame()
        card.setObjectName("sourceCard")
        card.setFixedWidth(480)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 44, 32, 44)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.choose_btn = QPushButton("Choose image")
        self.choose_btn.setObjectName("primaryButton")
        self.choose_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.choose_btn.clicked.connect(self.choose_image)
        card_layout.addWidget(self.choose_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        hero_layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)

        # fade-in للهيرو أول ما الصفحة تظهر
        self._opacity = QGraphicsOpacityEffect(self.hero)
        self._opacity.setOpacity(0.0)
        self.hero.setGraphicsEffect(self._opacity)

        self._fade = QPropertyAnimation(self._opacity, b"opacity", self)
        self._fade.setDuration(700)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._faded_in = False

    def showEvent(self, event):
        super().showEvent(event)
        if not self._faded_in:
            self._faded_in = True
            self._fade.start()

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose an image", "", IMAGE_FILTER)
        if path:  # لو قفل النافذة من غير اختيار مفيش حاجة تحصل
            self.image_chosen.emit(path)
