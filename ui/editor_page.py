from pathlib import Path

from PySide6.QtCore import Qt, QVariantAnimation, QEasingCurve, QTimer, Signal
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QScrollArea,
    QStackedWidget,
    QFileDialog,
    QMessageBox,
    QApplication,
)

from filters.color_filters import COLORS, black_white_filter
from registry import FILTERS
from session import EditSession
from ui.widgets import ImageViewer, PercentSlider, load_rgb, save_rgb

# ===== أبعاد =====
LEFT_WIDTH = 260  # عرض البانل الشمال وهو مفتوح
BOTTOM_HEIGHT = 84  # ارتفاع البانل اللي تحت وهو مفتوح
BTN_HEIGHT = 44  # ارتفاع الزرار العادي
ROW_GAP = 8  # المسافة تحت كل زرار عادي
ROW_HEIGHT = BTN_HEIGHT + ROW_GAP
COLOR_BTN_HEIGHT = 34  # أزرار الألوان أصغر شوية
COLOR_GAP = 6
COLOR_ROW_HEIGHT = COLOR_BTN_HEIGHT + COLOR_GAP
ACTION_BTN_HEIGHT = 36  # ارتفاع Reset / Compare / Save / Save to PC
ACTION_GAP = 6
ACTION_ROW_HEIGHT = ACTION_BTN_HEIGHT + ACTION_GAP
SLIDER_HEIGHT = PercentSlider.HEIGHT  # ارتفاع صندوق السلايدر وهو ظاهر

# أنواع الملفات
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.webp);;All files (*)"
EXPORT_FILTER = (
    "PNG (*.png);;JPEG (*.jpg *.jpeg);;BMP (*.bmp);;TIFF (*.tiff *.tif);;WEBP (*.webp)"
)
# امتداد الملف -> اسم الفلتر المقابل له في نافذة الحفظ (عشان يتختار لوحده)
EXPORT_TYPES = {
    ".png": "PNG (*.png)",
    ".jpg": "JPEG (*.jpg *.jpeg)",
    ".jpeg": "JPEG (*.jpg *.jpeg)",
    ".bmp": "BMP (*.bmp)",
    ".tiff": "TIFF (*.tiff *.tif)",
    ".tif": "TIFF (*.tiff *.tif)",
    ".webp": "WEBP (*.webp)",
}
# اسم فلتر البلاك آند وايت في الـ registry (بنلاقيه من الدالة، فمهما غيرت اسمه هيشتغل)
BW_KEY = next((k for k, v in FILTERS.items() if v["func"] is black_white_filter), None)

# ===== مجموعة Color Filter =====
# كل عنصر: (النص اللي يظهر, اسم الفلتر في الـ registry, هل ينزّل قايمة ألوان؟)
GROUP_TITLE = "Color Filter"
GROUP_ITEMS = [
    ("Colors", "Color Filter", True),
    ("Colors With White", "White & Color", True),
    ("Grayscale", "Grayscale", False),
]

# أزرار البانل اللي تحت: أسماء مؤقتة بس (لسه مفيش دوال وراها)
ADJUSTMENTS = ["Brightness", "Contrast", "Gamma", "Blur", "Sharpen", "Edge Detection"]


# =====================================================================
# عناصر مساعدة
# =====================================================================
def _tool_button(name):
    """زرار عادي. الـ && عشان Qt مايبلعش علامة & (كان بيعتبرها اختصار كيبورد)."""
    btn = QPushButton(name.replace("&", "&&"))
    btn.setObjectName("toolButton")
    btn.setFixedHeight(BTN_HEIGHT)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


def _color_button(name):
    """زرار لون: ملوّن بلون خفيف (شفافية قليلة) عشان يناسب الثيم الكحلي."""
    btn = QPushButton(name.title())
    btn.setObjectName("colorButton")
    btn.setFixedHeight(COLOR_BTN_HEIGHT)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)

    r, g, b = COLORS[name]["end"]  # لون الفلتر نفسه من color_filters
    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: rgba({r}, {g}, {b}, 0.14);
            border: 1px solid rgba({r}, {g}, {b}, 0.38);
        }}
        QPushButton:hover {{
            background-color: rgba({r}, {g}, {b}, 0.26);
            border: 1px solid rgba({r}, {g}, {b}, 0.90);
        }}
        QPushButton:pressed {{
            background-color: rgba({r}, {g}, {b}, 0.38);
        }}
        QPushButton[active="true"] {{
            background-color: rgba({r}, {g}, {b}, 0.34);
            border: 1px solid rgba({r}, {g}, {b}, 0.95);
        }}
    """)
    return btn


def _row(button, gap=ROW_GAP):
    """
    بيحط الزرار في "صف" = الزرار + المسافة اللي تحته.
    ليه؟ عشان لما الصف يصغّر للصفر المسافة تختفي معاه من غير قفزة.
    """
    row = QWidget()
    lay = QVBoxLayout(row)
    lay.setContentsMargins(0, 0, 0, gap)
    lay.setSpacing(0)
    lay.addWidget(button)
    row.setFixedHeight(button.minimumHeight() + gap)
    return row


def _action_row(button):
    """
    نفس فكرة _row بس المسافة فوق الزرار مش تحته،
    عشان آخر زرار ميبقاش تحته مسافة زيادة والهوامش تبقى متساوية.
    """
    row = QWidget()
    lay = QVBoxLayout(row)
    lay.setContentsMargins(0, ACTION_GAP, 0, 0)
    lay.setSpacing(0)
    lay.addWidget(button)
    row.setFixedHeight(ACTION_ROW_HEIGHT)
    return row


def _repolish(widget):
    """بيعيد تطبيق الـ QSS على الـ widget (بعد تغيير property زي active)."""
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)


def _with_suffix(path, selected_filter):
    """لو المستخدم كتب اسم من غير امتداد، بنضيف امتداد من نوع الملف اللي اختاره."""
    if Path(path).suffix:
        return path
    for label, ext in (
        ("JPEG", ".jpg"),
        ("BMP", ".bmp"),
        ("TIFF", ".tiff"),
        ("WEBP", ".webp"),
    ):
        if selected_filter.startswith(label):
            return path + ext
    return path + ".png"


class DropdownRow(QWidget):
    """
    زرار بينزّل قايمة ألوان تحته بأنيميشن، ولما تضغط عليه تاني بتقفل.
    الأب هو اللي بيخفي اللي حواليه (عشان المساحة) عن طريق set_hide_ratio.
    """

    height_changed = Signal()  # بيبلّغ الأب إن ارتفاعه اتغير
    toggled = Signal(bool, object)  # (اتفتح؟, هو نفسه)

    def __init__(self, title, color_names, parent=None):
        super().__init__(parent)
        self._open = False
        self._ratio = 0.0  # 0 = مقفولة، 1 = مفتوحة
        self._hide_ratio = 0.0  # 0 = ظاهر، 1 = مخفي بالكامل
        self._body_full = len(color_names) * COLOR_ROW_HEIGHT

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # الزرار اللي بتضغط عليه
        self.header = _tool_button(title)
        self.header.setProperty("active", False)
        self.header.clicked.connect(self.toggle)
        lay.addWidget(_row(self.header))

        # قايمة الألوان (ارتفاعها صفر في الأول)
        self.body = QWidget()
        body_lay = QVBoxLayout(self.body)
        body_lay.setContentsMargins(12, 0, 0, 0)  # مسافة من الشمال عشان تبان جواه
        body_lay.setSpacing(0)

        self.color_buttons = {}  # اسم اللون -> الزرار
        for name in color_names:
            btn = _color_button(name)
            self.color_buttons[name] = btn
            body_lay.addWidget(_row(btn, COLOR_GAP))

        self.body.setFixedHeight(0)
        lay.addWidget(self.body)
        self.setFixedHeight(ROW_HEIGHT)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(300)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.valueChanged.connect(self._on_ratio)

    def current_height(self):
        full = ROW_HEIGHT + round(self._body_full * self._ratio)
        return round(full * (1.0 - self._hide_ratio))

    def set_hide_ratio(self, ratio):
        """بيخفي الصف كله بالتدريج (بيستخدمه الأب لما قايمة تانية تتفتح)."""
        self._hide_ratio = ratio
        self.setFixedHeight(self.current_height())

    def _on_ratio(self, value):
        self._ratio = float(value)
        self.body.setFixedHeight(round(self._body_full * self._ratio))
        self.setFixedHeight(self.current_height())
        self.height_changed.emit()

    def toggle(self):
        self._open = not self._open
        self._anim.stop()
        self._anim.setStartValue(self._ratio)
        self._anim.setEndValue(1.0 if self._open else 0.0)
        self._anim.start()

        self.header.setProperty("active", self._open)  # متلوّن وهو مفتوح
        _repolish(self.header)
        self.toggled.emit(self._open, self)


# =====================================================================
# صفحة التعديل
# =====================================================================
class EditorPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # ===== الحالة (لازم تتعرّف قبل بناء البانل) =====
        self.session = None  # بيتعمل لما المستخدم يختار صورة
        self._source_path = None  # مسار الصورة اللي اتفتحت (للاسم الافتراضي وقت الحفظ)
        self._group_open = False
        self._group_ratio = 0.0  # 0 = مجموعة Color Filter مقفولة، 1 = مفتوحة
        self._focus_dd = (
            None  # القايمة المفتوحة حاليا (اللي بقية العناصر بتختفي عشانها)
        )
        self._focus_ratio = 0.0  # 0 = كله ظاهر، 1 = الباقي مخفي
        self._pending = False  # فيه فلتر متجرب ولسه ما اتحفظش؟ (Reset و Save)
        self._pending_ratio = 0.0
        self._edited = False  # الصورة مختلفة عن الأصلية؟ (Compare)
        self._edited_ratio = 0.0
        self._export_visible = False  # زرار Save to PC ظاهر؟
        self._export_ratio = 0.0
        self._slider_ratio = 0.0  # ظهور صندوق السلايدر

        # الفلتر الشغال دلوقتي: (اسم الفلتر, اللون أو None) + باراميتراته
        self._active_sel = None
        self._active_key = None
        self._active_params = {}
        self._sel_buttons = {}  # (اسم الفلتر, اللون أو None) -> الزرار بتاعه

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        self.left_panel = self._make_left_panel()
        self.bottom_panel = self._make_bottom_panel("Adjustments", ADJUSTMENTS)

        # ===== العمود اللي في النص: عنوان + الصورة + السلايدر + زرار الطي + البانل اللي تحت =====
        center = QVBoxLayout()
        center.setSpacing(12)

        image_title = QLabel("Your image")
        image_title.setObjectName("imageTitle")
        image_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.viewer = ImageViewer()
        self.viewer.setObjectName("imageViewer")

        # سلايدرين في نفس المكان (واحد بس ظاهر):
        #  - البلاك آند وايت: من -100 لـ +100 والصفر في النص = الأصلية
        #  - باقي الفلاتر: من 0 لـ 100 (نسبة الفلتر) وبيبدأ من 100
        self.bw_slider = PercentSlider(
            -100, 100, 0, "White & Black", "Black & White", "Original"
        )
        self.bw_slider.valueChanged.connect(self._on_bw_value)
        self.int_slider = PercentSlider(0, 100, 100, "Original", "Full effect")
        self.int_slider.valueChanged.connect(self._on_int_value)

        self.slider_stack = QStackedWidget()
        self.slider_stack.addWidget(self.bw_slider)
        self.slider_stack.addWidget(self.int_slider)

        self.slider_box = QWidget()
        slider_lay = QVBoxLayout(self.slider_box)
        slider_lay.setContentsMargins(16, 0, 16, 0)
        slider_lay.setSpacing(0)
        slider_lay.addWidget(self.slider_stack)
        self.slider_box.setFixedHeight(0)  # مخفي لحد ما تختار فلتر

        self.toggle_btn = QPushButton("› ‹")
        self.toggle_btn.setObjectName("toggleButton")
        self.toggle_btn.setFixedSize(64, 30)
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setToolTip("Hide panels")
        self.toggle_btn.clicked.connect(self.toggle_panels)

        center.addWidget(image_title)
        center.addWidget(self.viewer, 1)
        center.addWidget(self.slider_box)
        center.addWidget(self.toggle_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        center.addWidget(self.bottom_panel)

        layout.addWidget(self.left_panel)
        layout.addLayout(center, 1)

        # ===== الأنيميشنز =====
        self._anim = self._make_anim(380, self._on_panel_ratio)  # طي/فتح البانلين
        self._group_anim = self._make_anim(
            380, self._on_group_ratio
        )  # فتح/قفل مجموعة Color Filter
        self._focus_anim = self._make_anim(
            300, self._on_focus_ratio
        )  # إخفاء العناصر لما قايمة ألوان تتفتح
        self._pending_anim = self._make_anim(
            300, self._on_pending_ratio
        )  # ظهور Reset و Save
        self._edited_anim = self._make_anim(300, self._on_edited_ratio)  # ظهور Compare
        self._export_anim = self._make_anim(
            300, self._on_export_ratio
        )  # ظهور Save to PC
        self._slider_anim = self._make_anim(300, self._on_slider_ratio)  # ظهور السلايدر
        self._panels_open = True
        self._panel_ratio = 1.0
        # ===== تحديث الصورة وانت بتحرك السلايدر: مرة كل 30 ملي ثانية بالكتير =====
        self._slider_timer = QTimer(self)
        self._slider_timer.setSingleShot(True)
        self._slider_timer.setInterval(30)
        self._slider_timer.timeout.connect(self._run_slider_job)

    def _make_anim(self, duration, slot):
        anim = QVariantAnimation(self)
        anim.setDuration(duration)
        anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        anim.valueChanged.connect(slot)
        return anim

    @staticmethod
    def _run(anim, start, end):
        """بيشغّل الأنيميشن من القيمة الحالية للقيمة المطلوبة (حتى لو لسه شغال)."""
        anim.stop()
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.start()

    # =====================================================================
    # بناء العناصر
    # =====================================================================
    def _make_left_panel(self):
        panel = QFrame()
        panel.setObjectName("sidePanel")
        panel.setFixedWidth(LEFT_WIDTH)

        lay = QVBoxLayout(panel)
        lay.setContentsMargins(16, 18, 16, 18)
        lay.setSpacing(0)

        # ---- العنوان ----
        heading = QLabel("Filters")
        heading.setObjectName("panelTitle")
        lay.addWidget(heading)
        lay.addSpacing(14)

        # ---- قايمة الفلاتر جوا scroll (لو الشاشة صغيرة والقوايم اتفتحت) ----
        scroll = QScrollArea()
        scroll.setObjectName("panelScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setObjectName("scrollContent")
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(0, 0, 0, 0)
        c_lay.setSpacing(0)

        # زرار المجموعة: Color Filter. ضغطة تفتح وضغطة تانية تقفل
        self.group_btn = _tool_button(GROUP_TITLE)
        self.group_btn.setProperty("active", False)
        self.group_btn.clicked.connect(lambda: self._set_group(not self._group_open))
        c_lay.addWidget(_row(self.group_btn))

        # الفلاتر اللي جوا المجموعة (ارتفاعها صفر في الأول)
        self.sub_box = QWidget()
        sub_lay = QVBoxLayout(self.sub_box)
        sub_lay.setContentsMargins(
            12, 0, 0, 0
        )  # مسافة من الشمال عشان تبان جوا المجموعة
        sub_lay.setSpacing(0)

        self._dropdowns = []
        self._plain_rows = []
        for label, key, has_colors in GROUP_ITEMS:
            if has_colors:
                dd = DropdownRow(label, list(COLORS))  # Colors و Colors With White
                dd.height_changed.connect(self._update_sub_height)
                dd.toggled.connect(self._on_dropdown_toggled)
                for color, cbtn in dd.color_buttons.items():
                    # الضغط على لون: يجرب الفلتر بالون ده، وضغطة تانية عليه تلغيه
                    cbtn.clicked.connect(
                        lambda checked=False, k=key, c=color: self._on_filter_clicked(
                            k, color=c
                        )
                    )
                    self._sel_buttons[(key, color)] = cbtn
                self._dropdowns.append(dd)
                sub_lay.addWidget(dd)
            else:
                btn = _tool_button(label)
                btn.clicked.connect(
                    lambda checked=False, k=key: self._on_filter_clicked(k)
                )
                self._sel_buttons[(key, None)] = btn
                row = _row(btn)
                self._plain_rows.append(row)
                sub_lay.addWidget(row)

        self.sub_box.setFixedHeight(0)
        c_lay.addWidget(self.sub_box)

        # باقي الفلاتر (اللي مش في المجموعة): بتختفي لما المجموعة تتفتح
        grouped = {key for _, key, _ in GROUP_ITEMS}
        self.other_rows = []
        for key in FILTERS:
            if key in grouped:
                continue
            btn = _tool_button(key)
            btn.clicked.connect(lambda checked=False, k=key: self._on_filter_clicked(k))
            self._sel_buttons[(key, None)] = btn
            row = _row(btn)
            self.other_rows.append(row)
            c_lay.addWidget(row)

        c_lay.addStretch(1)
        scroll.setWidget(content)
        lay.addWidget(scroll, 1)

        # ---- تحت خالص: Reset ثم Compare ثم Save، وبعد الـ Save بيظهر Save to PC ----
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.setObjectName("resetButton")
        self.reset_btn.setFixedHeight(ACTION_BTN_HEIGHT)
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.setToolTip("Go back to the last saved state")
        self.reset_btn.clicked.connect(self.reset_edits)

        self.compare_btn = QPushButton("Compare with original")
        self.compare_btn.setObjectName("compareButton")
        self.compare_btn.setFixedHeight(ACTION_BTN_HEIGHT)
        self.compare_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.compare_btn.setToolTip("Hold to see the original image")
        self.compare_btn.pressed.connect(self.show_original)  # وانت ماسك: الأصلية
        self.compare_btn.released.connect(self.show_current)  # لما تسيب: ترجع لشغلك

        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("saveButton")
        self.save_btn.setFixedHeight(ACTION_BTN_HEIGHT)
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setToolTip("Keep the current edits as the new starting point")
        self.save_btn.clicked.connect(self.save_edits)

        self.export_btn = QPushButton("Save to PC")
        self.export_btn.setObjectName("exportButton")
        self.export_btn.setFixedHeight(ACTION_BTN_HEIGHT)
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.setToolTip("Save the saved image as a file on your computer")
        self.export_btn.clicked.connect(self.export_image)

        self.reset_row = _action_row(self.reset_btn)
        self.compare_row = _action_row(self.compare_btn)
        self.save_row = _action_row(self.save_btn)
        self.export_row = _action_row(self.export_btn)

        self.action_box = QWidget()
        act_lay = QVBoxLayout(self.action_box)
        act_lay.setContentsMargins(0, 0, 0, 0)
        act_lay.setSpacing(0)
        for row in (self.reset_row, self.compare_row, self.save_row, self.export_row):
            row.setFixedHeight(0)  # مخفيين لحد ما يحتاجوا يظهروا
            act_lay.addWidget(row)

        lay.addSpacing(ACTION_GAP)
        lay.addWidget(self.action_box)
        return panel

    def _make_bottom_panel(self, title, names):
        """بانل أفقي: عنوان + أزرار التعديلات، وفي آخره Change image و Reset all edits."""
        panel = QFrame()
        panel.setObjectName("bottomPanel")
        panel.setFixedHeight(BOTTOM_HEIGHT)

        lay = QHBoxLayout(panel)
        lay.setContentsMargins(20, 12, 20, 12)
        lay.setSpacing(10)

        heading = QLabel(title)
        heading.setObjectName("panelTitle")
        lay.addWidget(heading)
        lay.addSpacing(8)

        for name in names:
            lay.addWidget(_tool_button(name))

        lay.addStretch(1)

        # خط فاصل رفيع بين الأزرار دي والتعديلات
        sep = QFrame()
        sep.setObjectName("vSeparator")
        sep.setFixedSize(1, 36)
        lay.addWidget(sep)
        lay.addSpacing(6)

        # Change image: ظاهر من الأول
        self.change_btn = QPushButton("Change image")
        self.change_btn.setObjectName("changeImageButton")
        self.change_btn.setFixedHeight(BTN_HEIGHT)
        self.change_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.change_btn.setToolTip("Pick another image (the current one is removed)")
        self.change_btn.clicked.connect(self.change_image)
        lay.addWidget(self.change_btn)

        # Reset all edits: شغال بس لما الصورة تكون متعدلة
        self.reset_all_btn = QPushButton("Reset all edits")
        self.reset_all_btn.setObjectName("resetAllButton")
        self.reset_all_btn.setFixedHeight(BTN_HEIGHT)
        self.reset_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_all_btn.setToolTip("Bring the image back to its very first state")
        self.reset_all_btn.setEnabled(False)
        self.reset_all_btn.clicked.connect(self.reset_all_edits)
        lay.addWidget(self.reset_all_btn)

        return panel

    # =====================================================================
    # اختيار الفلتر وتطبيقه
    # =====================================================================
    def _on_filter_clicked(self, key, **params):
        """ضغطة على فلتر: لو هو الشغال دلوقتي بيتلغي، غير كده بيتفعّل."""
        if self.session is None:
            return
        sel = (key, params.get("color"))
        if sel == self._active_sel:
            self._cancel_active()
        else:
            self._activate(sel, key, params)

    def _activate(self, sel, key, params):
        """بيفعّل فلتر: يلوّن زراره، يظهر السلايدر المناسب، ويطبقه."""
        self._set_active_highlight(
            self._active_sel, False
        )  # الفلتر اللي قبله يتفك التلوين بتاعه
        self._active_sel, self._active_key, self._active_params = sel, key, params
        self._set_active_highlight(sel, True)

        if key == BW_KEY:
            # البلاك آند وايت: يبدأ من الصفر = الصورة من غير تأثير
            self.slider_stack.setCurrentWidget(self.bw_slider)
            self.bw_slider.reset()
            self.session.reset()
            self.viewer.set_array(self.session.current)
            self._set_pending(False)
            self._set_edited(self.session.has_edits)
        else:
            # باقي الفلاتر: يبدأ من 100% (الفلتر كامل) ويقدر ينزّل
            self.slider_stack.setCurrentWidget(self.int_slider)
            self.int_slider.reset()
            self._apply_active()

        self._run(self._slider_anim, self._slider_ratio, 1.0)

    def _deactivate(self):
        """بيشيل الفلتر الشغال: يفك التلوين ويخفي السلايدر (من غير ما يغيّر الصورة)."""
        self._set_active_highlight(self._active_sel, False)
        self._active_sel = None
        self._active_key = None
        self._active_params = {}
        self._run(self._slider_anim, self._slider_ratio, 0.0)

    def _cancel_active(self):
        """بيلغي الفلتر الشغال ويرجّع الصورة لآخر نقطة حفظ."""
        self.session.reset()
        self.viewer.set_array(self.session.current)
        self._deactivate()
        self._set_pending(False)
        self._set_edited(self.session.has_edits)

    def _apply_active(self):
        """بيطبق الفلتر الشغال (غير البلاك آند وايت) بنسبة السلايدر."""
        intensity = self.int_slider.value()
        if intensity == 0:
            self.session.reset()  # 0% = من غير تأثير
            self._set_pending(False)
        else:
            self.session.apply(
                self._active_key, intensity=intensity, **self._active_params
            )
            self._set_pending(True)
        self.viewer.set_array(self.session.current)
        self._set_edited(self.session.has_edits)

    def _on_int_value(self, v):
        """سلايدر النسبة (0..100) اتحرك."""
        if self.session is None or self._active_key is None or self._active_key == BW_KEY:
            return
        self._request_update()

    def _on_bw_value(self, v):
        """سلايدر البلاك آند وايت اتحرك."""
        if self.session is None or self._active_key != BW_KEY:
            return
        self._request_update()

    def _request_update(self):
        """
        لو فيه تحديث مستني منعملش واحد جديد، وهو لما يشتغل بيقرا آخر قيمة للسلايدر.
        كده الحركات السريعة بتتجمّع، والزرار بيتحرك فورا من غير ما ينتظر الفلتر.
        """
        if not self._slider_timer.isActive():
            self._slider_timer.start()

    def _run_slider_job(self):
        if self.session is None or self._active_key is None:
            return
        if self._active_key == BW_KEY:
            self._apply_bw(self.bw_slider.value())
        else:
            self._apply_active()

    def _apply_bw(self, v):
        """
        بيطبق البلاك آند وايت حسب مكان السلايدر:
          0   -> الأصلية (آخر نقطة حفظ)
          +   -> Black & White بعتبة = النسبة × 255 ÷ 100
          -   -> White & Black (العكس) بنفس الطريقة
        """
        if v == 0:
            self.session.reset()
            self._set_pending(False)
        else:
            threshold = round(abs(v) * 255 / 100)
            mix = 100 if v > 0 else 0                   # 100 = Black & White ، 0 = White & Black
            self.session.apply(BW_KEY, threshold=threshold, mix=mix)
            self._set_pending(True)
        self.viewer.set_array(self.session.current)
        self._set_edited(self.session.has_edits)

    def _set_active_highlight(self, sel, active):
        """بيلوّن زرار الفلتر الشغال (أو يفك التلوين)."""
        btn = self._sel_buttons.get(sel)
        if btn is not None:
            btn.setProperty("active", active)
            _repolish(btn)

    # =====================================================================
    # الصورة: تحميل / حفظ / ريست / مقارنة / تغيير / تصدير
    # =====================================================================
    def load_image(self, path):
        """بيحمّل الصورة ويبدأ جلسة تعديل جديدة (والقديمة بتتشال). بيرجع True لو نجح."""
        arr = load_rgb(path)
        if arr is None:
            return False  # الصورة القديمة بتفضل زي ما هي
        self.session = EditSession(arr)
        self._source_path = path
        self.viewer.set_array(self.session.original)    # بنعرض النسخة المصغرة
        self._deactivate()
        self._set_pending(False)
        self._set_edited(False)
        return True

    def save_edits(self):
        """Save: التعديل الحالي بقى نقطة البداية الجديدة (الـ Reset هيرجع لها)."""
        if self.session is None:
            return
        # الحفظ بيطبق الفلتر على الصورة كاملة الدقة (ممكن ياخد ثانية في الصور الكبيرة)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            self.session.save()
        finally:
            QApplication.restoreOverrideCursor()
        self._deactivate()                              # الفلتر خلص: السلايدر يتقفل والتلوين يتفك
        self._set_pending(False)                        # ودي اللي بتظهر Save to PC
        self._set_edited(self.session.has_edits)        # Compare يفضل ظاهر لأن الصورة مختلفة عن الأصلية  # Compare يفضل ظاهر لأن الصورة مختلفة عن الأصلية

    def reset_edits(self):
        """Reset: بيلغي الفلتر الشغال ويرجع لآخر حفظ (مش للصورة الأصلية)."""
        if self.session is None:
            return
        self._cancel_active()

    def reset_all_edits(self):
        """Reset all edits: بيرجّع الصورة لأول حالة ليها خالص (حتى التعديلات المحفوظة)."""
        if self.session is None or not self.session.has_edits:
            return
        if not self._confirm(
            "Bring the image back to its original state?\nSaved edits will be lost."
        ):
            return
        self.session.reset_all()
        self.viewer.set_array(self.session.current)
        self._deactivate()
        self._set_pending(False)
        self._set_edited(False)

    def change_image(self):
        """Change image: بيختار صورة تانية ويشيل القديمة خالص."""
        if self.session is not None and self.session.has_edits:
            if not self._confirm(
                "Opening another image will discard your current edits.\nContinue?"
            ):
                return
        path, _ = QFileDialog.getOpenFileName(self, "Choose an image", "", IMAGE_FILTER)
        if not path:
            return
        if not self.load_image(path):
            QMessageBox.warning(
                self,
                "Image Lab",
                "Couldn't open this file as an image. Try another one.",
            )

    def export_image(self):
        """Save to PC: بيفتح نافذة تختار منها المكان والاسم والنوع، وبيحفظ الصورة المحفوظة."""
        if save_rgb(path, self.session.full_saved):
            return

        # الاسم والنوع الافتراضيين: نفس فولدر الأصل ونفس امتداده + _edited
        default = "edited.png"
        initial_filter = EXPORT_TYPES[".png"]
        if self._source_path:
            src = Path(self._source_path)
            ext = src.suffix.lower()
            if ext not in EXPORT_TYPES:  # امتداد غريب: نرجع لـ PNG
                ext = ".png"
            default = str(src.with_name(src.stem + "_edited" + ext))
            initial_filter = EXPORT_TYPES[ext]

        path, selected = QFileDialog.getSaveFileName(
            self, "Save image to your PC", default, EXPORT_FILTER, initial_filter
        )
        if not path:
            return
        path = _with_suffix(path, selected)

        if save_rgb(path, self.session.saved):
            self.export_btn.setText("Saved!")  # تأكيد صغير ويرجع لاسمه بعد ثانية ونص
            QTimer.singleShot(1500, lambda: self.export_btn.setText("Save to PC"))
        else:
            QMessageBox.warning(
                self,
                "Image Lab",
                "Couldn't save the image. Try another location or format.",
            )

    def show_original(self):
        """Compare (وانت ماسك الزرار): بيعرض الصورة الأصلية الأولى خالص."""
        if self.session is not None:
            self.viewer.set_array(self.session.original)

    def show_current(self):
        """Compare (لما تسيب الزرار): بيرجع للصورة اللي بتشتغل عليها."""
        if self.session is not None:
            self.viewer.set_array(self.session.current)

    def _confirm(self, text):
        """سؤال تأكيد (نعم / لا)، والافتراضي لا."""
        answer = QMessageBox.question(
            self,
            "Image Lab",
            text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _set_pending(self, pending):
        """بيظهر/يخفي زرارين Reset و Save بأنيميشن."""
        if pending == self._pending:
            return
        self._pending = pending
        self._run(self._pending_anim, self._pending_ratio, 1.0 if pending else 0.0)
        self._update_export()

    def _set_edited(self, edited):
        """بيظهر/يخفي زرار Compare، وبيفعّل Reset all edits (ظاهرين طول ما الصورة مختلفة عن الأصلية)."""
        if edited == self._edited:
            return
        self._edited = edited
        self.reset_all_btn.setEnabled(edited)
        self._run(self._edited_anim, self._edited_ratio, 1.0 if edited else 0.0)
        self._update_export()

    def _update_export(self):
        """Save to PC بيظهر لما الصورة متعدلة ومفيش فلتر متجرب (يعني بعد Save)."""
        show = self._edited and not self._pending
        if show == self._export_visible:
            return
        self._export_visible = show
        self._run(self._export_anim, self._export_ratio, 1.0 if show else 0.0)

    # =====================================================================
    # الأنيميشن
    # =====================================================================
    def _apply_panel_sizes(self):
        """
        - الشمال: بيتأثر بزرار الطي بس
        - اللي تحت: بيتأثر بزرار الطي، وكمان بيختفي لما مجموعة Color Filter تتفتح
        """
        self.left_panel.setFixedWidth(round(LEFT_WIDTH * self._panel_ratio))
        self.bottom_panel.setFixedHeight(
            round(BOTTOM_HEIGHT * self._panel_ratio * (1.0 - self._group_ratio))
        )

    def _update_sub_height(self):
        """ارتفاع صندوق المجموعة = (الفلاتر العادية + القوايم) × نسبة فتح المجموعة."""
        plain_h = round(ROW_HEIGHT * (1.0 - self._focus_ratio)) * len(self._plain_rows)
        content = plain_h + sum(d.current_height() for d in self._dropdowns)
        self.sub_box.setFixedHeight(round(content * self._group_ratio))

    def _on_panel_ratio(self, value):
        self._panel_ratio = float(value)
        self._apply_panel_sizes()

    def _on_group_ratio(self, value):
        r = self._group_ratio = float(value)
        for row in self.other_rows:
            row.setFixedHeight(round(ROW_HEIGHT * (1.0 - r)))  # باقي الفلاتر بتختفي
        self._update_sub_height()  # فلاتر المجموعة بتطلع
        self._apply_panel_sizes()  # والبانل اللي تحت بينزل

    def _on_focus_ratio(self, value):
        """لما قايمة ألوان تتفتح: باقي عناصر المجموعة بتختفي بالتدريج (عشان المساحة)."""
        r = self._focus_ratio = float(value)
        plain_h = round(ROW_HEIGHT * (1.0 - r))
        for row in self._plain_rows:
            row.setFixedHeight(plain_h)
        for dd in self._dropdowns:
            dd.set_hide_ratio(0.0 if dd is self._focus_dd else r)
        self._update_sub_height()

    def _on_pending_ratio(self, value):
        self._pending_ratio = float(value)
        h = round(ACTION_ROW_HEIGHT * self._pending_ratio)
        self.reset_row.setFixedHeight(h)
        self.save_row.setFixedHeight(h)

    def _on_edited_ratio(self, value):
        self._edited_ratio = float(value)
        self.compare_row.setFixedHeight(round(ACTION_ROW_HEIGHT * self._edited_ratio))

    def _on_export_ratio(self, value):
        self._export_ratio = float(value)
        self.export_row.setFixedHeight(round(ACTION_ROW_HEIGHT * self._export_ratio))

    def _on_slider_ratio(self, value):
        self._slider_ratio = float(value)
        self.slider_box.setFixedHeight(round(SLIDER_HEIGHT * self._slider_ratio))

    def _on_dropdown_toggled(self, opened, dd):
        if opened:
            self._focus_dd = dd  # الباقي يختفي عشانها
        # لو اتقفلت: بنسيبها هي المركّزة لحد ما الباقي يرجع بالكامل
        self._run(self._focus_anim, self._focus_ratio, 1.0 if opened else 0.0)

    def _set_group(self, open_):
        """open_=True بيفتح مجموعة Color Filter، False بيقفلها ويرجّع كل حاجة."""
        if open_ == self._group_open:
            return
        self._group_open = open_
        self._run(self._group_anim, self._group_ratio, 1.0 if open_ else 0.0)

        self.group_btn.setProperty("active", open_)  # متلوّن وهو مفتوح
        _repolish(self.group_btn)

    def toggle_panels(self):
        self._panels_open = not self._panels_open
        self._run(self._anim, self._panel_ratio, 1.0 if self._panels_open else 0.0)

        self.toggle_btn.setText("› ‹" if self._panels_open else "‹ ›")
        self.toggle_btn.setToolTip(
            "Hide panels" if self._panels_open else "Show panels"
        )
