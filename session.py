import numpy as np

from registry import apply_filter

PREVIEW_MAX_SIDE = 2000  # أطول ضلع في النسخة المصغرة (للتجربة والعرض)


def make_preview(img, max_side=PREVIEW_MAX_SIDE):
    """
    بيصغّر الصورة بمتوسط البلوكات (جودة كويسة وسريع). لو الصورة أصغر من الحد بيرجّعها هي نفسها.
    """
    h, w = img.shape[:2]
    f = -(-max(h, w) // max_side)  # قسمة بالتقريب لفوق
    if f <= 1:
        return img
    h2, w2 = h // f, w // f
    small = img[: h2 * f, : w2 * f].reshape(h2, f, w2, f, 3).mean(axis=(1, 3))
    return np.round(small).astype(np.uint8)


class EditSession:
    """
    حالة التعديل على الصورة (مفيش فيها أي واجهة). فيه نسختين من كل حاجة:

    النسخة المصغرة (للعرض والتجربة السريعة، والواجهة بتشتغل عليها):
      original : الصورة الأصلية
      saved    : آخر نقطة حفظ (Save)، والـ Reset بيرجع لها
      current  : اللي معروض دلوقتي = نتيجة آخر فلتر جربته على saved

    النسخة كاملة الدقة (للحفظ على الجهاز):
      full_original : الأصلية بجودتها الكاملة (مبتتغيرش أبدا)
      full_saved    : آخر نقطة حفظ بجودتها الكاملة

    كل فلتر بيتجرب على saved مش على فلتر قبله. والفلتر بيتطبق على الصورة
    الكاملة مرة واحدة بس وقت Save.
    """

    def __init__(self, image):
        self.full_original = image
        self.full_saved = image

        self.original = make_preview(image)
        self.saved = self.original
        self.current = self.original

        self._scaled = self.original is not image  # الصورة اتصغرت فعلا؟
        self._op = None  # آخر فلتر متجرب: (الاسم, الباراميترات)

    def apply(self, name, **params):
        """بيجرب فلتر على آخر نقطة حفظ (على النسخة المصغرة)."""
        self.current = apply_filter(name, self.saved, **params)
        self._op = (name, params)

    def save(self):
        """بيثبّت الفلتر المتجرب: بيطبقه على الصورة كاملة الدقة مرة واحدة."""
        if self._op is None:
            return
        name, params = self._op
        if self._scaled:
            self.full_saved = apply_filter(name, self.full_saved, **params)
        else:
            self.full_saved = self.current  # الصورة أصلا صغيرة، هي نفسها
        self.saved = self.current
        self._op = None

    def reset(self):
        """بيرجع لآخر نقطة حفظ."""
        self.current = self.saved
        self._op = None

    def reset_all(self):
        """بيرجع الصورة لأول حالة ليها خالص (بيمسح كل التعديلات حتى المحفوظة)."""
        self.saved = self.original
        self.current = self.original
        self.full_saved = self.full_original
        self._op = None

    @property
    def has_edits(self):
        """فيه أي تعديل (محفوظ أو لسه) غير الصورة الأصلية؟"""
        return self.current is not self.original
