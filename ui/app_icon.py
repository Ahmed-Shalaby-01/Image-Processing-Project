from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPainterPath, QPen, QPixmap, QIcon

from ui.widgets import BOX_COLOR, SQUARE_COLOR, ACCENT_COLOR  # نفس ألوان اللودنج سكرين

NAVY = QColor("#0a1128")  # لون الإطار (يخلي الأيقونة تبان على أي خلفية)
BRUSH_PAINT = QColor("#8B5CF6")  # لون شعر الفرشة (عليه الدهان)
BRUSH_HANDLE = QColor("#3B82F6")  # لون مقبض الفرشة
BRUSH_METAL = QColor("#C9D6F2")  # الحلقة المعدنية اللي بين الشعر والمقبض


def _draw_photo(p):
    """الصورة: صندوق فاتح فيه نفس مشهد اللودنج سكرين (مربعين + كورة)."""
    frame = QRectF(3, 3, 46, 46)  # الإطار (سايب مكان للفرشة في الركن)
    path = QPainterPath()
    path.addRoundedRect(frame, 8, 8)

    p.save()
    p.setClipPath(path)
    p.fillPath(path, BOX_COLOR)

    # المشهد مرسوم على لوحة 64×64 زي اللودنج سكرين، فنصغّره على قد الإطار
    p.translate(frame.left(), frame.top())
    p.scale(frame.width() / 64.0, frame.height() / 64.0)
    p.setPen(Qt.PenStyle.NoPen)

    p.save()
    p.translate(20, 46)  # المربعين (زي لقطة الراحة في اللودنج)
    p.rotate(45)
    p.translate(12, 16)
    p.setBrush(ACCENT_COLOR)
    p.drawRect(QRectF(7, -59, 50, 50))  # المربع الخلفي
    p.setBrush(SQUARE_COLOR)
    p.drawRect(QRectF(-20, -20, 40, 40))  # المربع الأمامي
    p.restore()

    p.setBrush(ACCENT_COLOR)
    p.drawEllipse(QRectF(10, 10, 16, 16))  # الكورة
    p.restore()

    # حدود الإطار
    p.setPen(QPen(NAVY, 1.6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)


def _draw_brush(p):
    """الفرشة: مايلة 45 درجة، راسها على الصورة ومقبضها ناحية الركن اللي تحت على اليمين."""
    p.save()
    p.translate(37, 37)  # مكان راس الفرشة
    p.rotate(45)  # الميلان

    pen = QPen(NAVY, 1.4)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)

    # المقبض (بيضيق ناحية آخره)
    handle = QPainterPath()
    handle.moveTo(16, -3.6)
    handle.lineTo(36, -2.6)
    handle.lineTo(36, 2.6)
    handle.lineTo(16, 3.6)
    handle.closeSubpath()
    p.setBrush(BRUSH_HANDLE)
    p.drawPath(handle)

    # الحلقة المعدنية
    p.setBrush(BRUSH_METAL)
    p.drawRoundedRect(QRectF(9, -4.4, 8, 8.8), 1.5, 1.5)

    # الشعر (راسه مدبب)
    bristles = QPainterPath()
    bristles.moveTo(0, 0)
    bristles.quadTo(3, -5.5, 9.5, -4.2)
    bristles.lineTo(9.5, 4.2)
    bristles.quadTo(3, 5.5, 0, 0)
    bristles.closeSubpath()
    p.setBrush(BRUSH_PAINT)
    p.drawPath(bristles)
    p.restore()


def render_icon_pixmap(size):
    """بيرسم الأيقونة بمقاس معين (مربع)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 64.0, size / 64.0)  # الرسم كله على لوحة 64×64
    _draw_photo(p)
    _draw_brush(p)
    p.end()
    return pm


def make_app_icon():
    """أيقونة البرنامج بكذا مقاس (ويندوز بيختار المناسب: شريط المهام، العنوان، Alt+Tab)."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(render_icon_pixmap(size))
    return icon
