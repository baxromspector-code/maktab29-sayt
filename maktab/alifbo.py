"""Lotin yozuvini 2021-yilgi alifbo loyihasiga o'girish va aksincha.

    sh -> ş    ch -> ç    g' (gʻ) -> ğ    o' (oʻ) -> ō
    Sh -> Ş    Ch -> Ç    G' (Gʻ) -> Ğ    O' (Oʻ) -> Ō

Faqat odam o'qiydigan matnga qo'llanadi. Kod nomlari (maydonlar, URL,
CSS sinflari) o'zgarmaydi.
"""
import re

# o' va g' dagi belgi har xil yozilishi mumkin: ' ʻ ‘ ’ `
_BELGI = "'\u02bb\u2018\u2019`"
# o'/g' faqat keyin harf kelsa: "bo'lim" ha, "'bo'" kabi qo'shtirnoq yopilishi yo'q
_OG = re.compile(r"([oOgG])[" + _BELGI + r"](?=\w)")
# s'h (Is'hoq) kabi tutuqli holatlar tegilmaydi: oralig'ida belgi bor
_DIGRAF = re.compile(r"([sScC])([hH])")
# HTML belgilari (&nbsp; &shy;) buzilmasin
_ENTITY = re.compile(r"(&#?\w+;)")

_OG_YANGI = {"o": "\u014d", "O": "\u014c", "g": "\u011f", "G": "\u011e"}
_DIGRAF_YANGI = {"s": "\u015f", "S": "\u015e", "c": "\u00e7", "C": "\u00c7"}


def _bolak(matn):
    matn = _OG.sub(lambda m: _OG_YANGI[m.group(1)], matn)
    return _DIGRAF.sub(lambda m: _DIGRAF_YANGI[m.group(1)], matn)


def yangi_alifbo(matn):
    """'O'quvchilar ro'yxati, shahar' -> 'Ōquvçilar rōyxati, şahar'."""
    if not matn:
        return matn
    return "".join(q if _ENTITY.fullmatch(q) else _bolak(q) for q in _ENTITY.split(matn))


_ESKI = {"\u015f": "sh", "\u015e": "Sh", "\u00e7": "ch", "\u00c7": "Ch",
         "\u011f": "g'", "\u011e": "G'", "\u014d": "o'", "\u014c": "O'"}


def eski_alifbo(matn):
    """Teskari yo'nalish: 'Ōquvçi' -> 'O'quvchi'. Qidiruv va solishtirish uchun."""
    return "".join(_ESKI.get(h, h) for h in matn or "")
