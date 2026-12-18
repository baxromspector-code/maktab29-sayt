"""O'quvchilar ro'yxatini Excel (.xlsx) yoki CSV fayldan o'qish.

Maktablardagi ro'yxatlar har xil bo'ladi, shuning uchun bu modul moslashuvchan:
- F.I.Sh. bitta ustunda ("Karimov Aziz Botir o'g'li") yoki alohida ustunlarda;
- sinf ustunda ("5-A", "5 «А»", "5а") yoki har bir sinf alohida varaqda
  (varaq nomi "5-A");
- sarlavhalar o'zbekcha (lotin yoki kirill) yoki ruscha.

Natija: `Tahlil` obyekti. Unda saqlashga tayyor qatorlar va xatolar ro'yxati
bo'ladi. Bazaga yozish alohida qadam (`saqlash`): avval admin natijani
ko'rib chiqadi, keyin tasdiqlaydi.
"""
import csv
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime

from django.db import transaction

from .alifbo import eski_alifbo

# Kirill harfi -> sinf nomida ishlatiladigan lotin harfi.
# Diqqat: kirill "В" bu V, lotin "B" esa B. Ko'rinishi bir xil, kodi har xil.
KIRILL_LOTIN = {"А": "A", "Б": "B", "В": "V", "Г": "G", "Д": "D", "Е": "E", "Ж": "J"}

# Cheklovlar: 1033 o'quvchi uchun bemalol yetadi, lekin buzuq yoki ataylab
# shishirilgan fayl (masalan, siqilganda 1 MB, ochilganda 5 GB bo'ladigan
# "zip-bomba") serverni qotirib qo'ymasin.
ENG_KOP_QATOR = 10_000
ENG_KOP_USTUN = 30
ENG_KATTA_OCHILGAN = 50 * 1024 * 1024   # .xlsx ichidagi fayllar jami 50 MB

# Sarlavha qaysi maydonga tegishli: normallashtirilgan sarlavhada shu so'zlardan
# biri bo'lsa, ustun o'sha maydonga biriktiriladi. Tartib muhim: "fish" avval
# tekshiriladi, aks holda "familiya ism" ustuni "familiya" bo'lib qolardi.
SARLAVHALAR = [
    ("fish", ["fish", "fio", "фио", "familiya ism", "ism familiya", "toliq ism",
              "oquvçining ismi", "фамилия имя"]),
    ("otasining_ismi", ["otasining", "sharifi", "отчество", "отасининг"]),
    ("familiya", ["familiya", "фамилия", "фамилияси", "surname"]),
    ("ism", ["ism", "имя", "исми", "name"]),
    ("sinf", ["sinf", "класс", "синф", "class"]),
    ("tugilgan_sana", ["tugilgan", "туғилган", "рождения", "birth"]),
    ("jinsi", ["jins", "пол", "жинс"]),
    ("ota_ona_telefon", ["telefon", "телефон", "tel", "тел"]),
]


@dataclass
class Tahlil:
    qatorlar: list = field(default_factory=list)      # saqlashga tayyor lug'atlar
    xatolar: list = field(default_factory=list)       # (joy, sabab)
    takrorlar: list = field(default_factory=list)     # (joy, F.I.Sh.): bazada yoki faylda bor
    yangi_sinflar: set = field(default_factory=set)   # bazada yo'q sinf nomlari


def _norm(matn):
    """Sarlavhani solishtirish uchun: kichik harf, tutuq belgilari va nuqtalarsiz.

    Yangi alifbodagi harflar (ş, ç, ğ, ō) eskisiga qaytariladi: "Fiş" ham,
    "F.I.Sh." ham bir xil "fish" bo'ladi.
    """
    matn = eski_alifbo(str(matn or "")).lower()
    matn = re.sub(r"[’‘ʻʼ'`.\-_№#]", "", matn)
    return re.sub(r"\s+", " ", matn).strip()


def sinf_nomi(qiymat):
    """'5 «а»', '5А', '5-A sinf' -> '5-A'. Tanib bo'lmasa None."""
    if qiymat is None:
        return None
    matn = str(qiymat).upper().replace("SINF", "").replace("СИНФ", "").replace("КЛАСС", "")
    m = re.search(r"(\d{1,2})\s*[-–—]?\s*[\"«'“]?\s*([A-ZА-ЯЁ])", matn)
    if not m:
        return None
    raqam, harf = int(m.group(1)), KIRILL_LOTIN.get(m.group(2), m.group(2))
    if not 1 <= raqam <= 11 or not ("A" <= harf <= "Z"):
        return None  # masalan kirill "Ё": lotinga mos harfi yo'q
    return f"{raqam}-{harf}"


def _sana(qiymat):
    if qiymat in (None, ""):
        return None
    if isinstance(qiymat, datetime):
        return qiymat.date()
    if isinstance(qiymat, date):
        return qiymat
    matn = str(qiymat).strip()
    for shakl in ("%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%y"):
        try:
            return datetime.strptime(matn, shakl).date()
        except ValueError:
            pass
    raise ValueError(f"sanani tuşunib bōlmadi: «{matn}»")


def _jins(qiymat):
    q = _norm(qiymat)
    if not q:
        return ""
    if q[0] in "oўмmeэ":   # o'g'il, ўғил, мужской, male, erkak, эркак
        return "o"
    if q[0] in "qқжfkк":   # qiz, қиз, женский, female
        return "q"
    return ""


def _matn(qiymat):
    if qiymat is None:
        return ""
    if isinstance(qiymat, float) and qiymat.is_integer():
        qiymat = int(qiymat)  # Excel telefonni 998901234567.0 qilib beradi
    return re.sub(r"\s+", " ", str(qiymat)).strip()


def _varaqlar(fayl, nomi):
    """Fayldagi har bir varaqni (nom, qatorlar) ko'rinishida beradi."""
    nomi = nomi.lower()
    if nomi.endswith(".xlsx"):
        from openpyxl import load_workbook
        try:
            with zipfile.ZipFile(fayl) as zf:
                ochilgan = sum(i.file_size for i in zf.infolist())
        except zipfile.BadZipFile:
            raise ValueError("Bu haqiqiy .xlsx fayl emas")
        if ochilgan > ENG_KATTA_OCHILGAN:
            raise ValueError("Fayl içidagi ma'lumot juda katta")
        fayl.seek(0)
        kitob = load_workbook(fayl, read_only=True, data_only=True)
        jami = 0
        for varaq in kitob.worksheets:
            qatorlar = []
            for qator in varaq.iter_rows(values_only=True, max_col=ENG_KOP_USTUN):
                jami += 1
                if jami > ENG_KOP_QATOR:
                    kitob.close()
                    raise ValueError(f"Faylda {ENG_KOP_QATOR} dan ortiq qator bor")
                qatorlar.append(qator)
            yield varaq.title, qatorlar
        kitob.close()
    elif nomi.endswith(".csv"):
        xom = fayl.read()
        for kodlash in ("utf-8-sig", "cp1251"):
            try:
                matn = xom.decode(kodlash)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Fayl kodlaşini aniqlab bōlmadi (UTF-8 yoki Windows-1251 bōlişi kerak)")
        ajratgich = ";" if matn.count(";") > matn.count(",") else ","
        qatorlar = []
        for qator in csv.reader(io.StringIO(matn), delimiter=ajratgich):
            if len(qatorlar) >= ENG_KOP_QATOR:
                raise ValueError(f"Faylda {ENG_KOP_QATOR} dan ortiq qator bor")
            qatorlar.append(qator[:ENG_KOP_USTUN])
        yield "CSV", qatorlar
    else:
        raise ValueError("Faqat .xlsx yoki .csv fayl yuklang. Eski .xls bōlsa, Excel'da "
                         "«Saqlaş sifatida → Excel kitobi (.xlsx)» qiling.")


def _sarlavhani_top(qatorlar):
    """Birinchi 15 qator ichidan sarlavha qatorini topadi: {maydon: ustun_raqami}."""
    for i, qator in enumerate(qatorlar[:15]):
        ustunlar = {}
        for j, katak in enumerate(qator):
            n = _norm(katak)
            if not n:
                continue
            for maydon, sozlar in SARLAVHALAR:
                if maydon not in ustunlar and any(_norm(s) in n for s in sozlar):
                    ustunlar[maydon] = j
                    break
        if "fish" in ustunlar or {"familiya", "ism"} <= ustunlar.keys():
            return i, ustunlar
    return None, {}


def tahlil_qil(fayl, nomi, mavjud_sinflar):
    """Faylni o'qib, `Tahlil` qaytaradi. Bazaga hech narsa yozmaydi.

    mavjud_sinflar: bazadagi sinf nomlari to'plami ({"1-A", "1-B", ...}).
    """
    from .models import Oquvchi

    natija = Tahlil()
    # Takror: F.I.Sh., sinf VA tug'ilgan sana bir xil. Sana ham kiradi, chunki bir
    # sinfda bir xil ismli ikki bola bo'lishi mumkin, ularni tashlab yubormaslik kerak.
    bazada = {
        (f.lower(), i.lower(), o.lower(), s, t)
        for f, i, o, s, t in Oquvchi.objects.values_list(
            "familiya", "ism", "otasining_ismi", "sinf__nomi", "tugilgan_sana")
    }
    faylda = set()

    for varaq_nomi, qatorlar in _varaqlar(fayl, nomi):
        bosh, ustun = _sarlavhani_top(qatorlar)
        if bosh is None:
            if any(any(k not in (None, "") for k in q) for q in qatorlar):
                natija.xatolar.append((f"«{varaq_nomi}» varaği",
                                       "sarlavha topilmadi: «F.I.Ş.» yoki «Familiya» va «Ism» ustunlari kerak"))
            continue
        varaq_sinfi = sinf_nomi(varaq_nomi)
        if "sinf" not in ustun and not varaq_sinfi:
            natija.xatolar.append((f"«{varaq_nomi}» varaği",
                                   "«Sinf» ustuni yōq va varaq nomidan ham sinfni aniqlab bōlmadi"))
            continue

        for n, qator in enumerate(qatorlar[bosh + 1:], start=bosh + 2):
            def ol(maydon):
                j = ustun.get(maydon)
                return qator[j] if j is not None and j < len(qator) else None

            joy = f"«{varaq_nomi}», {n}-qator"
            if "fish" in ustun:
                qismlar = _matn(ol("fish")).split(" ")
                familiya, ism = (qismlar + ["", ""])[:2]
                otasi = " ".join(qismlar[2:])
            else:
                familiya, ism = _matn(ol("familiya")), _matn(ol("ism"))
                otasi = ""
            if ustun.get("otasining_ismi") is not None:
                otasi = _matn(ol("otasining_ismi"))

            if not familiya and not ism:
                continue  # bo'sh qator yoki "Jami: 31" kabi pastki qator
            if not familiya or not ism:
                natija.xatolar.append((joy, "familiya yoki ism yetişmayapti"))
                continue

            sinf = sinf_nomi(ol("sinf")) if "sinf" in ustun else varaq_sinfi
            if not sinf:
                natija.xatolar.append((joy, f"sinfni tuşunib bōlmadi: «{_matn(ol('sinf'))}»"))
                continue
            try:
                sana = _sana(ol("tugilgan_sana"))
            except ValueError as e:
                natija.xatolar.append((joy, str(e)))
                continue

            kalit = (familiya.lower(), ism.lower(), otasi.lower(), sinf, sana)
            if kalit in bazada or kalit in faylda:
                natija.takrorlar.append((joy, " ".join(filter(None, [familiya, ism, otasi]))))
                continue
            faylda.add(kalit)
            if sinf not in mavjud_sinflar:
                natija.yangi_sinflar.add(sinf)
            natija.qatorlar.append({
                "familiya": familiya[:60], "ism": ism[:60], "otasining_ismi": otasi[:60],
                "sinf": sinf, "jinsi": _jins(ol("jinsi")),
                "tugilgan_sana": sana.isoformat() if sana else None,
                "ota_ona_telefon": _matn(ol("ota_ona_telefon"))[:20],
            })
    return natija


@transaction.atomic
def saqlash(qatorlar, sinf_yaratish=False):
    """Tahlil qilingan qatorlarni bazaga yozadi. Hammasi yoki hech biri."""
    from .models import Oquvchi, Sinf

    sinflar = {s.nomi: s for s in Sinf.objects.all()}
    yetishmaydi = {q["sinf"] for q in qatorlar} - sinflar.keys()
    if yetishmaydi:
        if not sinf_yaratish:
            raise ValueError("Bazada yōq sinflar: " + ", ".join(sorted(yetishmaydi)))
        for nomi in yetishmaydi:
            sinf = Sinf(nomi=nomi)
            sinf.full_clean()  # "5-A" formatini modeldagi validator tekshiradi
            sinf.save()
            sinflar[nomi] = sinf

    Oquvchi.objects.bulk_create([
        Oquvchi(**{**q, "sinf": sinflar[q["sinf"]],
                   "tugilgan_sana": date.fromisoformat(q["tugilgan_sana"]) if q["tugilgan_sana"] else None})
        for q in qatorlar
    ], batch_size=500)
    return len(qatorlar)
