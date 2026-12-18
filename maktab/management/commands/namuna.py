"""
Namuna ma'lumotlar: python manage.py namuna

Saytni sinab ko'rish uchun bazani to'ldiradi: 33 ta sinf (1–11-sinflar, har birida A, B, V),
o'qituvchilar, dars jadvali va yangiliklar. Ismlar va voqealar o'ylab topilgan,
haqiqiy ma'lumotlarni admin panel orqali kiriting.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from maktab.models import Dars, Oqituvchi, Sinf, Yangilik

# ---------- Sinflar: 11 ta parallel × 3 ta harf = 33 ta sinf ----------
HARFLAR = ["A", "B", "V"]
SINFLAR = [f"{raqam}-{harf}" for raqam in range(1, 12) for harf in HARFLAR]

# ---------- O'qituvchilar ----------
# Boshlang'ich sinflar (1–4) o'qituvchilari: har bir sinfga bittadan, jami 12 ta
BOSHLANGICH = [
    "Aliyeva Mohira", "Hamidova Sevara", "Jōrayeva Nodira", "Ismoilova Gulçehra",
    "Ortiqova Dildora", "Rasulova Mavluda", "Saidova Kamola", "Turğunova Şahnoza",
    "Umarova Lola", "Valiyeva Muqaddas", "Xasanova Barno", "Zokirova Iroda",
]

# Fan o'qituvchilari: ism, fan, toifa, tajriba
FAN_OQITUVCHILARI = [
    ("Toşmatov Bahodir", "Matematika", "oliy", 18),
    ("Islomov Şoxrux", "Matematika", "2", 6),
    ("Qurbonova Madina", "Matematika", "1", 11),
    ("Sultonov Ravşan", "Matematika", "oliy", 24),
    ("Karimova Dilnoza", "Ona tili va adabiyot", "oliy", 22),
    ("Boboyeva Munisa", "Ona tili va adabiyot", "1", 13),
    ("Mahmudova Zulfiya", "Ona tili va adabiyot", "2", 8),
    ("Rahimova Nigora", "Ingliz tili", "1", 9),
    ("Azimova Sitora", "Ingliz tili", "2", 4),
    ("Normatov Javohir", "Ingliz tili", "mutaxassis", 2),
    ("Polvonova Feruza", "Ingliz tili", "1", 10),
    ("Mirzayeva Zarina", "Rus tili", "mutaxassis", 3),
    ("Fayziyeva Olga", "Rus tili", "oliy", 27),
    ("Nazarov Otabek", "Tarix", "oliy", 25),
    ("Ruziyev Uluğbek", "Tarix", "1", 12),
    ("Yusupov Jasur", "Fizika", "1", 12),
    ("Davronov Akmal", "Fizika", "2", 7),
    ("Abdullayeva Malika", "Kimyo", "oliy", 20),
    ("Qodirova Feruza", "Biologiya", "1", 14),
    ("Eşmatova Yulduz", "Biologiya", "2", 5),
    ("Sobirova Gulnora", "Geografiya", "2", 7),
    ("Ergaşev Sardor", "Informatika", "2", 5),
    ("Rustamov Doniyor", "Informatika", "mutaxassis", 1),
    ("Xolmatov Anvar", "Jismoniy tarbiya", "1", 11),
    ("Bekmurodov Şerzod", "Jismoniy tarbiya", "2", 6),
]

# ---------- Fanlar ----------
# 1–4-sinf: Ingliz tili va Jismoniy tarbiyadan boshqa hammasini sinf o'qituvchisi o'tadi
BOSHLANGICH_FANLAR = [
    "Ona tili", "Matematika", "Ōqiş savodxonligi", "Tabiiy fan", "Ingliz tili",
    "Jismoniy tarbiya", "Tasviriy san'at", "Musiqa", "Texnologiya", "Tarbiya",
]
YUQORI_FANLAR = [
    "Matematika", "Ona tili va adabiyot", "Ingliz tili", "Tarix", "Fizika",
    "Biologiya", "Jismoniy tarbiya", "Kimyo", "Geografiya", "Informatika", "Rus tili",
]
MUTAXASSIS_FANLAR = {"Ingliz tili", "Jismoniy tarbiya"}  # boshlang'ichda ham mutaxassis o'tadi


def darslar_soni(sinf_raqami):
    """Kuniga nechta dars: kichik sinflarda kamroq."""
    if sinf_raqami <= 4:
        return 4
    if sinf_raqami <= 6:
        return 5
    return 6


YANGILIKLAR = [
    ("Fan olimpiadasining tuman bosqiçi natijalari",
     "Ōquvçilarimiz matematika va kimyo fanlaridan sovrinli ōrinlarni egalladi.",
     "Tuman bosqiçida maktabimizdan 14 nafar ōquvçi qatnaşdi. Matematika fanidan "
     "9-A sinf ōquvçisi birinçi ōrinni, kimyo fanidan 11-B sinf ōquvçisi ikkinçi "
     "ōrinni egalladi.\n\nĞoliblar viloyat bosqiçiga yōllanma oldi. Ularni tayyorlagan "
     "ōqituvçilarga minnatdorçilik bildiramiz.", 2),
    ("Ota-onalar yiğilişi 20-dekabr kuni bōlib ōtadi",
     "Yiğiliş soat 17:00 da maktab majlislar zalida boşlanadi.",
     "Kun tartibida: birinçi çorak yakunlari, qişki ta'til davridagi tōgaraklar "
     "jadvali va maktab oşxonasi bōyiça takliflar.\n\nBarça ota-onalarni kutib qolamiz.", 5),
    ("Maktab kutubxonasiga 300 dan ortiq yangi kitob keldi",
     "Badiiy adabiyot, ensiklopediyalar va ingliz tilidagi kitoblar ōquvçilar uçun oçiq.",
     "Kutubxona har kuni 8:30 dan 16:00 gaça işlaydi. Kitob oliş uçun ōquvçi "
     "guvohnomasi yetarli.\n\nKitobxonlar klubi har payşanba kuni kutubxonada yiğiladi.", 9),
    ("Robototexnika tōgaragi ōz işini boşladi",
     "5–9-sinf ōquvçilari uçun haftasiga ikki marta maşğulot.",
     "Maşğulotlar seşanba va juma kunlari soat 15:00 da informatika xonasida ōtadi. "
     "Ōquvçilar konstruktor yiğiş va oddiy dasturlaşni ōrganadi.", 16),
    ("Kuzgi sport musobaqalari yakunlandi",
     "Mini-futbol bōyiça 10-V sinf jamoasi ğolib bōldi.",
     "Musobaqalarda 7–11-sinflarning 15 ta jamoasi qatnaşdi. Voleybol bōyiça birinçi "
     "ōrinni 9-A sinf qizlar jamoasi oldi.", 30),
    ("Bilimlar kuni tantanali ōtdi",
     "Yangi ōquv yili birinçi qōnğiroq bilan boşlandi.",
     "Tantanali tadbirda 1-A, 1-B va 1-V sinflarga qadam qōygan ōquvçilar va ularning "
     "ota-onalari iştirok etdi.", 101),
    ("Qişki ta'til jadvali e'lon qilindi",
     "Ta'til 28-dekabrdan 10-yanvargaça davom etadi.",
     "Ta'til davomida kutubxona va sport zali oçiq bōladi. Tōgaraklar jadvali "
     "maktab e'lonlar taxtasida.", 1),
]


def slug_yasash(matn):
    # yangi alifbo harflari (ş, ç, ğ, ō) URL uchun oddiy lotinga qaytariladi
    from maktab.alifbo import eski_alifbo
    matn = eski_alifbo(matn)
    for belgi in ["'", "‘", "’", "ʻ", "ʼ"]:
        matn = matn.replace(belgi, "")
    harflar = [c.lower() if c.isalnum() else "-" for c in matn]
    slug = "-".join(filter(None, "".join(harflar).split("-")))
    return slug[:120].rstrip("-")  # modeldagi max_length=120 dan oshmasin


class Command(BaseCommand):
    help = "Saytni sinaş uçun namuna ma'lumotlar bilan tōldiradi (33 ta sinf)"

    def add_arguments(self, parser):
        parser.add_argument("--tozalash", action="store_true",
                            help="Avval eski ōqituvçi, sinf, dars va yangiliklarni ōçiradi")

    @transaction.atomic  # xato chiqsa, hech narsa yozilmaydi (hammasi yoki hech narsa)
    def handle(self, *args, **opts):
        if opts["tozalash"]:
            Dars.objects.all().delete()
            Sinf.objects.all().delete()
            Oqituvchi.objects.all().delete()
            Yangilik.objects.all().delete()

        if Sinf.objects.exists():
            self.stdout.write(self.style.WARNING(
                "Bazada sinflar allaqaçon bor. Qaytadan tōldiriş uçun: "
                "python manage.py namuna --tozalaş"
            ))
            return

        sinf_oqituvchilari, fan_boyicha = self.oqituvchilar_yarat()
        sinflar = self.sinflar_yarat(sinf_oqituvchilari, fan_boyicha)
        self.jadval_tuz(sinflar, sinf_oqituvchilari, fan_boyicha)
        self.yangiliklar_yarat()

        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: {Oqituvchi.objects.count()} ōqituvçi, {Sinf.objects.count()} sinf, "
            f"{Dars.objects.count()} dars, {Yangilik.objects.count()} yangilik."
        ))

    # ---------- 1. O'qituvchilar ----------
    def oqituvchilar_yarat(self):
        tartib = 0
        fan_boyicha = {}  # "Matematika" -> [o'qituvchi, o'qituvchi, ...]
        for ism, fan, toifa, tajriba in FAN_OQITUVCHILARI:
            o = Oqituvchi.objects.create(ism=ism, fan=fan, toifa=toifa,
                                         tajriba=tajriba, tartib=tartib)
            fan_boyicha.setdefault(fan, []).append(o)
            tartib += 1

        # Boshlang'ich sinf o'qituvchilari: 1-A, 1-B, 1-V, 2-A, ... tartibida
        sinf_oqituvchilari = {}
        boshlangich_sinflar = [s for s in SINFLAR if int(s.split("-")[0]) <= 4]
        for i, (ism, sinf_nomi) in enumerate(zip(BOSHLANGICH, boshlangich_sinflar)):
            o = Oqituvchi.objects.create(
                ism=ism, fan="Boşlanğiç ta'lim",
                toifa=["oliy", "1", "2", "mutaxassis"][i % 4],
                tajriba=3 + (i * 7) % 25, tartib=tartib,
            )
            sinf_oqituvchilari[sinf_nomi] = o
            tartib += 1
        return sinf_oqituvchilari, fan_boyicha

    # ---------- 2. Sinflar va sinf rahbarlari ----------
    def sinflar_yarat(self, sinf_oqituvchilari, fan_boyicha):
        # 5–11-sinflar uchun rahbarlar: fan o'qituvchilaridan navbat bilan, takrorlanmasdan
        fan_oqituvchilari = [o for royxat in fan_boyicha.values() for o in royxat]
        sinflar = []
        navbat = 0
        for nomi in SINFLAR:
            if nomi in sinf_oqituvchilari:
                rahbar = sinf_oqituvchilari[nomi]
            else:
                rahbar = fan_oqituvchilari[navbat % len(fan_oqituvchilari)]
                navbat += 1
            sinflar.append(Sinf.objects.create(nomi=nomi, rahbar=rahbar))
        return sinflar

    # ---------- 3. Dars jadvali ----------
    def jadval_tuz(self, sinflar, sinf_oqituvchilari, fan_boyicha):
        """
        Oddiy "ochko'z" (greedy) algoritm: har bir kun va soat uchun sinflarni birma-bir
        ko'rib chiqamiz va shu soatda BO'SH o'qituvchisi bor fanni tanlaymiz.
        Shunda bitta o'qituvchi bir vaqtda ikki sinfga tushib qolmaydi.
        """
        darslar = []
        for kun, _ in Dars.KUNLAR:
            for soat in range(1, 7):
                band = set()  # shu soatda band bo'lgan o'qituvchilar
                for i, sinf in enumerate(sinflar):
                    raqam = sinf.raqam
                    if soat > darslar_soni(raqam):
                        continue
                    boshlangich = raqam <= 4
                    fanlar = BOSHLANGICH_FANLAR if boshlangich else YUQORI_FANLAR
                    # har bir sinf, kun va soat uchun fanlar ro'yxati boshqa joydan boshlanadi
                    boshi = (kun * 5 + soat * 3 + i) % len(fanlar)
                    navbatdagi = fanlar[boshi:] + fanlar[:boshi]

                    tanlov = None
                    for fan in navbatdagi:
                        if boshlangich and fan not in MUTAXASSIS_FANLAR:
                            tanlov = (fan, sinf_oqituvchilari[sinf.nomi])
                            break
                        bosh = [o for o in fan_boyicha.get(fan, []) if o.pk not in band]
                        if bosh:
                            tanlov = (fan, bosh[0])
                            break
                    if tanlov is None:  # hamma band bo'lsa, o'qituvchisiz qoldiramiz
                        tanlov = (navbatdagi[0], None)

                    fan, oqituvchi = tanlov
                    if oqituvchi:
                        band.add(oqituvchi.pk)
                    darslar.append(Dars(sinf=sinf, kun=kun, soat=soat, fan=fan, oqituvchi=oqituvchi))

        # bulk_create — minglab darsni bitta so'rov bilan yozadi (bittalab yozishdan ancha tez)
        Dars.objects.bulk_create(darslar)

    # ---------- 4. Yangiliklar ----------
    def yangiliklar_yarat(self):
        hozir = timezone.now()
        for sarlavha, qisqacha, matn, necha_kun_oldin in YANGILIKLAR:
            Yangilik.objects.create(
                slug=slug_yasash(sarlavha), sarlavha=sarlavha, qisqacha=qisqacha, matn=matn,
                sana=hozir - timedelta(days=necha_kun_oldin),
            )
