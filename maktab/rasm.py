"""Yuklangan rasmlarni telefon uchun yengillashtirish.

Admin telefondan 4000x3000, 4-5 MB surat yuklasa, saytni ochgan har bir
ota-onaning telefoni shuni yuklab, kichraytirib chizishi kerak bo'lardi.
Arzon Android telefonda bu sahifani sezilarli sekinlashtiradi. Shuning uchun
rasm bazaga yozilishidan oldin eng uzun tomoni 1600 px gacha kichraytiriladi
va siqiladi (odatda 150-300 KB bo'ladi).
"""
import os
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageOps

ENG_KATTA = 1600          # px, eng uzun tomon
SIFAT = 82                # JPEG sifati: ko'zga farq sezilmaydi, hajm 5-10 baravar kichik
ENG_KOP_PIKSEL = 40_000_000   # 40 MP: eng yaxshi telefon kamerasidan ham katta


def piksel_tekshir(fayl):
    """Rasm o'lchami (eni x bo'yi) chegaradan oshmasin.

    Kichik fayl ichiga ochilganda gigabaytlab xotira oladigan "dekompressiya
    bombasi" yashirilishi mumkin. Image.open() faqat sarlavhani o'qiydi,
    shuning uchun o'lchamni rasmni to'liq ochmasdan tekshiramiz.
    """
    fayl.seek(0)
    with Image.open(fayl) as rasm:
        eni, boyi = rasm.size
    fayl.seek(0)
    if eni * boyi > ENG_KOP_PIKSEL:
        raise ValidationError(f"Rasm juda katta: {eni}x{boyi}. Eng ko'pi 40 megapiksel bo'lsin.")


def kichraytir(fayl, eng_katta=ENG_KATTA):
    """(baytlar, kengaytma) qaytaradi. Rasm allaqachon kichik bo'lsa, None."""
    piksel_tekshir(fayl)
    rasm = Image.open(fayl)
    if rasm.format == "JPEG":
        rasm.draft("RGB", (eng_katta * 2, eng_katta * 2))   # JPEG'ni kichraytirib o'qish: kamroq xotira
    rasm = ImageOps.exif_transpose(rasm)          # telefon suratini to'g'ri burish
    hajm = getattr(fayl, "size", 0) or 0
    if max(rasm.size) <= eng_katta and hajm <= 400 * 1024:
        fayl.seek(0)
        return None
    rasm.thumbnail((eng_katta, eng_katta), Image.Resampling.LANCZOS)
    chiqish = BytesIO()
    shaffof = rasm.mode in ("RGBA", "LA") or (rasm.mode == "P" and "transparency" in rasm.info)
    if shaffof:
        rasm.save(chiqish, "PNG", optimize=True)
        return chiqish.getvalue(), ".png"
    rasm.convert("RGB").save(chiqish, "JPEG", quality=SIFAT, optimize=True, progressive=True)
    return chiqish.getvalue(), ".jpg"


def _rasm_tekshir(fayl):
    if fayl and not getattr(fayl, "_committed", True):
        piksel_tekshir(fayl.file)


class KichikRasmField(models.ImageField):
    """ImageField, lekin saqlashdan oldin rasmni kichraytiradi."""
    default_validators = [_rasm_tekshir]

    def pre_save(self, model_instance, add):
        fayl = getattr(model_instance, self.attname)
        if fayl and not fayl._committed:
            natija = kichraytir(fayl.file)
            if natija:
                baytlar, kengaytma = natija
                nom = os.path.splitext(os.path.basename(fayl.name))[0] + kengaytma
                fayl.file = ContentFile(baytlar, name=nom)
                fayl.name = nom
        return super().pre_save(model_instance, add)
