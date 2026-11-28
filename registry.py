import numpy as np
from filters.color_filters import (
    COLORS,
    color_filter,
    white_color_filter,
    grayscale_filter,
    black_white_filter,
    invert_filter,
    sepia_filter,
)

# =====================================================================
# أنواع الباراميترات اللي الواجهة هتفهمها:
#   slider : {"type": "slider", "min", "max", "default"}  -> QSlider
#   choice : {"type": "choice", "options", "default"}     -> QComboBox
# =====================================================================
COLOR_PARAM = {"type": "choice", "options": list(COLORS), "default": "red"}
THRESHOLD_PARAM = {"type": "slider", "min": 0, "max": 255, "default": 128}
MIX_PARAM = {
    "type": "slider",
    "min": 0,
    "max": 100,
    "default": 100,
}  # 0 = White & Black ، 100 = Black & White

# Slider الشدة: بيتضاف تلقائي لكل الفلاتر (مش محتاج تكتبه في كل فلتر)
INTENSITY_PARAM = {"type": "slider", "min": 0, "max": 100, "default": 100}

# =====================================================================
# الفلاتر: اسم يظهر في القايمة -> دالته + باراميتراتها الخاصة
# لتزويد فلتر جديد: دالة في filters/ + سطر هنا، والـ intensity بيجيله لوحده
# =====================================================================
FILTERS = {
    "Color Filter": {"func": color_filter, "params": {"color": COLOR_PARAM}},
    "White & Color": {"func": white_color_filter, "params": {"color": COLOR_PARAM}},
    "Grayscale": {"func": grayscale_filter, "params": {}},
    "Black And White": {
        "func": black_white_filter,
        "params": {"threshold": THRESHOLD_PARAM, "mix": MIX_PARAM},
    },
    "Invert": {"func": invert_filter, "params": {}},
    "Sepia": {"func": sepia_filter, "params": {}},
}


def blend(original, filtered, intensity):
    """بيخلط الأصلية مع المفلترة. intensity من 0 لـ 100."""
    t = intensity / 100.0
    if t >= 1.0:
        return filtered  # 100% -> الفلتر كامل من غير حساب
    out = original.astype(np.float32) * (1 - t) + filtered.astype(np.float32) * t
    return np.round(out).astype(np.uint8)


def apply_filter(name, img, intensity=100, **params):
    """
    النقطة الوحيدة اللي الواجهة هتناديها.
    img: الصورة الأصلية دايما (RGB uint8) ، مش الصورة المفلترة قبل كده.
    """
    filtered = FILTERS[name]["func"](img, **params)
    return blend(img[:, :, :3], filtered, intensity)
