from django.conf import settings
from django.utils.functional import SimpleLazyObject


def _oquvchilar_soni():
    """Bazadagi faol o'quvchilar soni. Baza hali bo'sh bo'lsa, settings'dagi son."""
    from .models import Oquvchi
    return Oquvchi.objects.filter(faol=True).count() or settings.MAKTAB["oquvchilar_soni"]


def maktab(request):
    """Har bir shablonga {{ maktab.nomi }}, {{ maktab.telefon }} va h.k. beradi.

    oquvchilar_soni "dangasa" (SimpleLazyObject): bazaga so'rov faqat shablon
    shu sonni haqiqatan chiqarganda yuboriladi, boshqa sahifalarda yuborilmaydi.
    """
    return {"maktab": {**settings.MAKTAB, "oquvchilar_soni": SimpleLazyObject(_oquvchilar_soni)}}
