from PySide6.QtCore import (
    Qt,
    QVariantAnimation,
    QEasingCurve,
    QRectF,
    QPointF,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPainterPath,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QBrush,
    QPixmap,
    QImage,
    QImageReader,
    QPen,
)
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy
import numpy as np

# ===== ألوان اللودر (عدّلها هنا لو عايز تغير الشكل) =====
BOX_COLOR = QColor("#EAF2FF")  # الصندوق (فاتح عشان يبان على الكحلي)
SQUARE_COLOR = QColor("#5AA9FF")  # المربع الأمامي (أزرق فاتح)
ACCENT_COLOR = QColor("#1E6BFF")  # المربع الخلفي والكورة (أزرق قوي)

# ===== الـ keyframes: (نسبة من الدورة 0..1, القيمة) زي @keyframes في الـ CSS =====
SLIDE_FRAMES = [(0.00, -35), (0.20, 2), (0.25, -2), (0.75, -2), (0.80, 2), (1.00, -35)]
ROTATE_FRAMES = [(0.00, -15), (0.25, 0), (0.75, 0), (1.00, 25)]

_EASE = QEasingCurve(QEasingCurve.Type.InOutSine)  # قريبة من ease-in-out


def _keyframes(t, frames):
    """بتحسب القيمة عند اللحظة t (0..1) بين الـ keyframes مع easing."""
    for (t0, v0), (t1, v1) in zip(frames, frames[1:]):
        if t0 <= t <= t1:
            p = _EASE.valueForProgress((t - t0) / (t1 - t0))
            return v0 + (v1 - v0) * p
    return frames[-1][1]


class LoaderWidget(QWidget):
    """نسخة Qt من الـ CSS loader (64x64 بالأصل، بنكبّره بـ scale)."""

    SIZE = 64

    def __init__(self, scale=2.0, parent=None):
        super().__init__(parent)
        self._scale = scale
        self._t = 0.0  # مكان الأنيميشن في الدورة (0..1)
        self.setFixedSize(int(self.SIZE * scale), int(self.SIZE * scale))

        # أنيميشن بيعد من 0 لـ 1 كل ثانيتين وبيكرر لنهاية الدنيا
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(2000)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._on_tick)
        self._anim.start()

    def _on_tick(self, value):
        self._t = value
        self.update()  # يطلب إعادة الرسم

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(self._scale, self._scale)

        # الصندوق بحواف مدورة، وكل اللي بعده بيتقص جواه (overflow: hidden)
        box = QPainterPath()
        box.addRoundedRect(QRectF(0, 0, self.SIZE, self.SIZE), 4, 4)
        p.setClipPath(box)
        p.fillPath(box, BOX_COLOR)
        p.setPen(Qt.PenStyle.NoPen)

        # --- المربع الطالع/النازل (:before) ---
        bottom = _keyframes(self._t, SLIDE_FRAMES)
        p.save()
        p.translate(20, 44 - bottom)  # مركز العنصر
        p.rotate(45)
        p.translate(12, 16)  # translate(30%, 40%)
        p.setBrush(ACCENT_COLOR)
        p.drawRect(QRectF(7, -59, 50, 50))  # الـ box-shadow (المربع الخلفي)
        p.setBrush(SQUARE_COLOR)
        p.drawRect(QRectF(-20, -20, 40, 40))  # المربع الأمامي
        p.restore()

        # --- الكورة المتأرجحة (:after) بتدور حوالين نقطة بعيدة ---
        angle = _keyframes(self._t, ROTATE_FRAMES)
        p.save()
        p.translate(45, 155)  # transform-origin
        p.rotate(angle)
        p.setBrush(ACCENT_COLOR)
        p.drawEllipse(QRectF(-35, -145, 16, 16))
        p.restore()


class SplashScreen(QWidget):
    """شاشة البداية: اللودر + اسم البرنامج + Loading... بنقط متحركة."""

    def __init__(self):
        super().__init__()
        self.setObjectName("splash")
        self.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground, True
        )  # عشان الـ QSS يلون الخلفية
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        )
        self.resize(480, 360)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(22)

        self.loader = LoaderWidget(scale=2.0)
        title = QLabel("Image Processing")  # غيّر الاسم براحتك
        title.setObjectName("splashTitle")
        self.sub = QLabel("Loading")
        self.sub.setObjectName("splashSub")

        for w in (self.loader, title, self.sub):
            layout.addWidget(w, alignment=Qt.AlignmentFlag.AlignCenter)

        # النقط المتحركة: Loading -> Loading. -> Loading.. -> Loading...
        self._dots = 0
        self._dot_timer = QTimer(self)
        self._dot_timer.timeout.connect(self._tick_dots)
        self._dot_timer.start(400)

        # في نص الشاشة
        self.move(self.screen().availableGeometry().center() - self.rect().center())

    def _tick_dots(self):
        self._dots = (self._dots + 1) % 4
        self.sub.setText("Loading" + "." * self._dots)


class HeroTitle(QWidget):
    """
    عنوان من جزئين على نفس السطر:
    - الجزء العادي (Welcome to) بلون أبيض
    - اسم البراند (Image Lab) بتدرج ألوان (gradient)
    الـ QSS مبيعرفش يعمل gradient على النص، فبنرسمه بإيدينا.
    """

    PLAIN_COLOR = QColor("#E6EDF7")
    GRADIENT = [
        (0.0, "#38BDF8"),
        (0.5, "#3B82F6"),
        (1.0, "#A78BFA"),
    ]  # سماوي -> أزرق -> بنفسجي
    PAD = 6  # هامش حوالين النص

    def __init__(
        self, plain="Welcome to", brand="Image Lab", pixel_size=48, parent=None
    ):
        super().__init__(parent)
        self._plain = plain + " "
        self._brand = brand

        self._font = QFont()
        self._font.setPixelSize(pixel_size)
        self._font.setWeight(QFont.Weight.Bold)

        fm = QFontMetrics(self._font)
        self._plain_w = fm.horizontalAdvance(self._plain)
        self._brand_w = fm.horizontalAdvance(self._brand)
        self.setFixedSize(
            self._plain_w + self._brand_w + 2 * self.PAD, fm.height() + 2 * self.PAD
        )

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setFont(self._font)

        fm = QFontMetrics(self._font)
        baseline = self.PAD + fm.ascent()

        # الجزء العادي
        p.setPen(self.PLAIN_COLOR)
        p.drawText(self.PAD, baseline, self._plain)

        # اسم البراند بالتدرج
        x0 = self.PAD + self._plain_w
        grad = QLinearGradient(x0, 0, x0 + self._brand_w, 0)
        for pos, color in self.GRADIENT:
            grad.setColorAt(pos, QColor(color))

        path = QPainterPath()
        path.addText(x0, baseline, self._font, self._brand)
        p.fillPath(path, QBrush(grad))


def load_rgb(path):
    """بيقرا الصورة من الملف ويرجّعها numpy array (H, W, 3) بصيغة RGB uint8، أو None لو فشل."""
    reader = QImageReader(path)
    reader.setAutoTransform(True)  # يظبط اتجاه صور الموبايل (EXIF)
    qimg = reader.read()
    if qimg.isNull():
        return None

    qimg = qimg.convertToFormat(QImage.Format.Format_RGB888)
    w, h, bpl = qimg.width(), qimg.height(), qimg.bytesPerLine()
    buf = np.frombuffer(qimg.constBits(), dtype=np.uint8, count=bpl * h)
    # كل سطر ممكن يتحشى بزيادة (bpl > w*3)، فبنقص الزيادة وبناخد نسخة مستقلة
    return buf.reshape(h, bpl)[:, : w * 3].reshape(h, w, 3).copy()


class ImageViewer(QLabel):
    """
    عارض الصورة: بيعرضها في النص بنفس النسبة (من غير تمطيط)،
    وبيصغّرها/يكبّرها لوحده لما حجم المساحة يتغير (زي وقت طي البانلات).
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None  # الصورة الأصلية بحجمها الكامل
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(1, 1)  # عشان يقدر يصغر
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def set_array(self, arr):
        """بيعرض numpy array بصيغة (H, W, 3) RGB uint8."""
        arr = np.ascontiguousarray(arr)
        h, w = arr.shape[:2]
        qimg = QImage(arr.data, w, h, 3 * w, QImage.Format.Format_RGB888)
        self._pixmap = QPixmap.fromImage(
            qimg
        )  # بيعمل نسخة، فمفيش مشكلة لو الـ array اتغير
        self._refresh()

    def _refresh(self):
        if self._pixmap is not None:
            self.setPixmap(
                self._pixmap.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh()  # نعيد الحجم مع كل تغيير في المساحة


class PercentSlider(QWidget):
    """
    سلايدر نسبة مئوية بخطوة 5 (من غير كسور)، والرقم مكتوب فوق الزرار.
      - ثنائي الاتجاه (minimum < 0 مثلا -100..+100): الصفر في النص وعليه خط،
        والجزء الملون بيتمد من النص: أزرق لليمين وبنفسجي للشمال.
      - أحادي الاتجاه (minimum = 0 مثلا 0..100): الجزء الملون من أول الخط لحد الزرار.
    """

    valueChanged = Signal(int)

    STEP = 5
    MARGIN_X = 30  # مسافة من الحواف (عشان الرقم ميتقصش)
    HEIGHT = 76
    GROOVE_Y = 40  # مكان الخط الأفقي من فوق

    def __init__(
        self,
        minimum=0,
        maximum=100,
        default=0,
        left_text="",
        right_text="",
        center_text="",
        parent=None,
    ):
        super().__init__(parent)
        self._min = minimum
        self._max = maximum
        self._default = default
        self._value = default
        self._bipolar = minimum < 0  # فيه جزء سالب؟
        self._dragging = False
        self._left_text = left_text
        self._right_text = right_text
        self._center_text = center_text

        self.setFixedHeight(self.HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)  # عشان الأسهم في الكيبورد تشتغل

    # ---------- القيمة ----------
    def value(self):
        return self._value

    def set_value(self, v, emit=True):
        """بيقرّب القيمة لأقرب خطوة (5) وبيحصرها بين الحد الأدنى والأقصى."""
        v = int(round(v / self.STEP)) * self.STEP
        v = max(self._min, min(self._max, v))
        if v == self._value:
            return
        self._value = v
        self.update()
        if emit:
            self.valueChanged.emit(v)

    def reset(self, emit=False):
        """بيرجّع السلايدر للقيمة الافتراضية (من غير ما يبعت إشارة غير لو طلبت)."""
        self.set_value(self._default, emit)

    # ---------- تحويل بين مكان الماوس والقيمة ----------
    def _track(self):
        return self.MARGIN_X, self.width() - self.MARGIN_X

    def _x_for(self, v):
        left, right = self._track()
        return left + (v - self._min) / (self._max - self._min) * (right - left)

    def _value_at(self, x):
        left, right = self._track()
        ratio = (x - left) / max(1, right - left)
        return self._min + ratio * (self._max - self._min)

    # ---------- الماوس والكيبورد ----------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.setFocus()
            self.set_value(self._value_at(event.position().x()))

    def mouseMoveEvent(self, event):
        if self._dragging:
            self.set_value(self._value_at(event.position().x()))

    def mouseReleaseEvent(self, event):
        self._dragging = False

    def wheelEvent(self, event):
        step = self.STEP if event.angleDelta().y() > 0 else -self.STEP
        self.set_value(self._value + step)
        event.accept()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Down):
            self.set_value(self._value - self.STEP)
        elif key in (Qt.Key.Key_Right, Qt.Key.Key_Up):
            self.set_value(self._value + self.STEP)
        else:
            super().keyPressEvent(event)

    # ---------- الرسم ----------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        left, right = self._track()
        origin = 0 if self._bipolar else self._min  # النقطة اللي التلوين بيبدأ منها
        ox = self._x_for(origin)
        hx = self._x_for(self._value)  # مكان الزرار
        gy = self.GROOVE_Y

        # الخط الأفقي
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#1c2b57"))
        p.drawRoundedRect(QRectF(left, gy - 3, right - left, 6), 3, 3)

        # الجزء الملون من نقطة البداية لحد الزرار
        if self._value != origin:
            p.setBrush(QColor("#8b5cf6") if self._value < origin else QColor("#3b82f6"))
            x0, x1 = sorted((ox, hx))
            p.drawRoundedRect(QRectF(x0, gy - 3, x1 - x0, 6), 3, 3)

        # خط النص (الصفر): للسلايدر الثنائي بس
        if self._bipolar:
            pen = QPen(QColor("#7f93b8"), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(ox, gy - 14), QPointF(ox, gy + 14))

        # الزرار
        p.setPen(QPen(QColor("#0a1128"), 3))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(hx, gy), 9, 9)

        # الرقم فوق الزرار (+30% / -30% للثنائي، و 30% للأحادي)
        value_font = QFont()
        value_font.setPixelSize(13)
        value_font.setWeight(QFont.Weight.Bold)
        p.setFont(value_font)
        p.setPen(QColor("#e6edf7") if self._value != origin else QColor("#9fb0d0"))
        text = (
            f"{self._value:+d}%"
            if (self._bipolar and self._value)
            else f"{self._value}%"
        )
        p.drawText(QRectF(hx - 30, 2, 60, 18), Qt.AlignmentFlag.AlignCenter, text)

        # الكلمات الصغيرة تحت (اختيارية)
        small = QFont()
        small.setPixelSize(11)
        p.setFont(small)
        p.setPen(QColor("#6f83aa"))
        y, h = 58, 14
        p.drawText(
            QRectF(8, y, 140, h),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._left_text,
        )
        p.drawText(
            QRectF(self.width() - 148, y, 140, h),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            self._right_text,
        )
        if self._center_text:
            p.drawText(
                QRectF(ox - 50, y, 100, h),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                self._center_text,
            )


def save_rgb(path, arr):
    """بيحفظ numpy array (H, W, 3) RGB uint8 كملف صورة. الصيغة بتتحدد من امتداد الملف. بيرجع True لو نجح."""
    arr = np.ascontiguousarray(arr)
    h, w = arr.shape[:2]
    qimg = QImage(arr.data, w, h, 3 * w, QImage.Format.Format_RGB888)
    return qimg.save(path, None, 95)  # 95 = جودة الـ JPEG (بتتجاهل في باقي الصيغ)
