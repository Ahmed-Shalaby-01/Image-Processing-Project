import numpy as np
from matplotlib import colormaps  # للألوان الأساسية بس (Reds/Greens/Blues)

# =====================================================================
# تعريف الألوان: كل لون بيتعرف بـ 4 حاجات
#   mask    : بنضرب بيها قنوات الصورة (R, G, B) في فلتر اللون العادي
#   end     : اللون النهائي (القيمة 255) في فلتر White and Color
#   sources : القنوات اللي بتتحكم في شدة اللون في فلتر White and Color
#   cmap    : (اختياري) colormap جاهز من matplotlib للألوان الأساسية
# لتزويد لون جديد: ضيف سطر هنا وخلاص، ومفيش حاجة تانية بتتغير
# =====================================================================
COLORS = {
    "red": {
        "mask": (1.0, 0.0, 0.0),
        "end": (255, 0, 0),
        "sources": [0],
        "cmap": "Reds",
    },
    "green": {
        "mask": (0.0, 1.0, 0.0),
        "end": (0, 255, 0),
        "sources": [1],
        "cmap": "Greens",
    },
    "blue": {
        "mask": (0.0, 0.0, 1.0),
        "end": (0, 0, 255),
        "sources": [2],
        "cmap": "Blues",
    },
    "yellow": {"mask": (1.0, 1.0, 0.0), "end": (255, 255, 0), "sources": [0, 1]},
    "orange": {"mask": (1.0, 0.5, 0.0), "end": (255, 128, 0), "sources": [0, 1]},
    "cyan": {"mask": (0.0, 1.0, 1.0), "end": (0, 255, 255), "sources": [1, 2]},
    "purple": {"mask": (0.5, 0.0, 1.0), "end": (128, 0, 255), "sources": [0, 2]},
}


def _get_color(color):
    """دالة مساعدة: بترجع تعريف اللون وبتتأكد إن الاسم صح."""
    if color not in COLORS:
        raise ValueError(f"لون غلط: {color} (المتاح: {list(COLORS)})")
    return COLORS[color]


# ---------------- الفلتر 1: اللون على خلفية سودا ----------------
def color_filter(img, color="red"):
    """
    Red / Green / Blue / Yellow / Orange / Cyan / Purple
    بنضرب الصورة في الـ mask بتاعة اللون، فالصورة بتفضل بتفاصيلها بس بلون واحد.
    img: RGB uint8  ->  بترجع RGB uint8
    """
    mask = np.array(_get_color(color)["mask"], dtype=np.float32)
    out = img.astype(np.float32) * mask  # ضرب كل قناة في معاملها
    return np.round(out).astype(np.uint8)


# ---------------- الفلتر 2: White and Color ----------------
def white_color_filter(img, color="red"):
    """
    White and Red / Green / ...: تدرج من الأبيض لللون المختار.
    للأحمر والأخضر والأزرق: نفس نتيجة imshow(channel, cmap='Reds') بالظبط.
    img: RGB uint8  ->  بترجع RGB uint8
    """
    info = _get_color(color)

    # شدة اللون: متوسط القنوات المسؤولة عنه (للأساسي هي قناة واحدة)
    ch = img[:, :, info["sources"]].astype(np.float32).mean(axis=2)

    # imshow بيمط القيم من أقل قيمة لأكبر قيمة قبل التلوين، فنعمل نفس الحاجة
    lo, hi = ch.min(), ch.max()
    norm = (ch - lo) / (hi - lo) if hi > lo else np.zeros_like(ch)

    if "cmap" in info:
        # الألوان الأساسية: نفس الـ colormap بتاعك
        rgba = colormaps[info["cmap"]](norm)
        return np.round(rgba[:, :, :3] * 255).astype(np.uint8)

    # الألوان التانية: تدرج من الأبيض (norm=0) لللون النهائي (norm=1)
    end = np.array(info["end"], dtype=np.float32)
    out = 255.0 - norm[:, :, None] * (255.0 - end)
    return np.round(out).astype(np.uint8)


# ---------------- الفلتر 3: Grayscale ----------------
def grayscale_filter(img):
    """
    تحويل الصورة لدرجات الرمادي (Luminosity method).
    بنستخدم أوزان العين البشرية: الأخضر أحس بيه أكتر من الأحمر، والأحمر أكتر من الأزرق.
    gray = 0.299*R + 0.587*G + 0.114*B
    img: RGB uint8  ->  بترجع RGB uint8 (الـ 3 قنوات متساوية، فالواجهة تعرضها عادي)
    """
    weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    gray = img[:, :, :3].astype(np.float32) @ weights  # (H, W)
    gray = np.round(gray).astype(np.uint8)
    return np.stack([gray, gray, gray], axis=-1)  # نكررها 3 مرات عشان تفضل RGB


# ---------------- دالة مساعدة للفلترين 4 و 5 ----------------
def _binary_mask(img, threshold):
    """
    بترجع مصفوفة True/False: True = البكسل أفتح من الـ threshold.
    الخطوات: نحول للرمادي (نفس أوزان grayscale_filter) وبعدين نقارن بالـ threshold.
    """
    weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    gray = img[:, :, :3].astype(np.float32) @ weights  # (H, W)
    return gray >= threshold


# ---------------- الفلتر 4: Black & White (فلتر واحد بدل اتنين) ----------------
def black_white_filter(img, threshold=128, mix=100):
    """
    أبيض وأسود بس من غير درجات رمادي.
    threshold : من 0 لـ 255 ، الفاتح (>= threshold) = أبيض والغامق = أسود
    mix       : من 0 لـ 100 ، السلايدر اللي بيختار بين الشكلين:
                100 = Black & White (الفاتح أبيض)
                0   = White & Black (العكس: الفاتح بيبقى أسود)
                القيم اللي بينهم بتمزج الاتنين (النص بالظبط = رمادي مسطح)
    img: RGB uint8  ->  بترجع RGB uint8
    """
    mask = _binary_mask(img, threshold)
    normal = np.where(mask, 255.0, 0.0)               # الفاتح أبيض
    inverted = 255.0 - normal                          # العكس (كان فلتر White & Black)

    t = np.clip(mix, 0, 100) / 100.0
    bw = np.round(inverted * (1.0 - t) + normal * t).astype(np.uint8)
    return np.stack([bw, bw, bw], axis=-1)

# ---------------- الفلتر 6: Invert (Negative) ----------------
def invert_filter(img):
    """
    النيجاتيف: كل بكسل بيتقلب (الفاتح يبقى غامق والغامق فاتح) وكل لون بيتحول لعكسه.
    الأحمر -> سيان، الأبيض -> أسود، وهكذا.
    القانون: new = 255 - old (لكل قناة)
    img: RGB uint8  ->  بترجع RGB uint8
    """
    return 255 - img[:, :, :3]  # uint8 فمفيش overflow


# ---------------- الفلتر 7: Sepia ----------------
def sepia_filter(img):
    """
    تأثير الصور القديمة (بني مصفر).
    كل قناة جديدة = مزيج من القنوات الأصلية الثلاثة (مصفوفة Sepia القياسية).
    img: RGB uint8  ->  بترجع RGB uint8
    """
    # كل صف = معاملات (R, G, B) لحساب قناة واحدة من الناتج
    matrix = np.array(
        [
            [0.393, 0.769, 0.189],  # R الجديدة
            [0.349, 0.686, 0.168],  # G الجديدة
            [0.272, 0.534, 0.131],  # B الجديدة
        ],
        dtype=np.float32,
    )

    out = img[:, :, :3].astype(np.float32) @ matrix.T  # ضرب المصفوفة على كل بكسل
    return np.clip(out, 0, 255).astype(np.uint8)  # clip ضروري: القيم ممكن تعدي 255
