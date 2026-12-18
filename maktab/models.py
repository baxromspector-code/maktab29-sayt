from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Value
from django.db.models.functions import Cast, Left, StrIndex
from django.urls import reverse
from django.utils import timezone


class Yangilik(models.Model):
    """Maktab yangiliklari. Har bir obyekt — bazadagi bitta qator."""

    sarlavha = models.CharField("Sarlavha", max_length=200)
    slug = models.SlugField("Havola nomi", unique=True, max_length=120,
                            help_text="Manzildagi nom, masalan: bilimlar-kuni-2026")
    qisqacha = models.CharField("Qisqacha", max_length=300)
    matn = models.TextField("To'liq matn")
    rasm = models.ImageField("Rasm", upload_to="yangiliklar/", blank=True)
    sana = models.DateTimeField("Sana", default=timezone.now)
    chop_etilgan = models.BooleanField("Saytda ko'rinsin", default=True)

    class Meta:
        verbose_name = "Yangilik"
        verbose_name_plural = "Yangiliklar"
        ordering = ["-sana"]  # eng yangisi birinchi

    def __str__(self):
        return self.sarlavha

    def get_absolute_url(self):
        return reverse("maktab:yangilik", args=[self.slug])


class Oqituvchi(models.Model):
    TOIFALAR = [
        ("oliy", "Oliy toifa"),
        ("1", "Birinchi toifa"),
        ("2", "Ikkinchi toifa"),
        ("mutaxassis", "Mutaxassis"),
    ]

    ism = models.CharField("F.I.Sh.", max_length=150)
    fan = models.CharField("Fan", max_length=100)
    toifa = models.CharField("Toifa", max_length=20, choices=TOIFALAR, default="mutaxassis")
    tajriba = models.PositiveSmallIntegerField("Ish tajribasi (yil)", default=0)
    rasm = models.ImageField("Rasm", upload_to="oqituvchilar/", blank=True)
    tartib = models.PositiveSmallIntegerField("Tartib raqami", default=0,
                                              help_text="Kichik raqam ro'yxatda yuqorida turadi")

    class Meta:
        verbose_name = "O'qituvchi"
        verbose_name_plural = "O'qituvchilar"
        ordering = ["tartib", "ism"]

    def __str__(self):
        return f"{self.ism} ({self.fan})"

    @property
    def bosh_harflar(self):
        """Rasm bo'lmasa, ism-familiyaning bosh harflari ko'rsatiladi."""
        qismlar = self.ism.split()
        return "".join(q[0] for q in qismlar[:2]).upper()


class Sinf(models.Model):
    nomi = models.CharField(
        "Sinf", max_length=10, unique=True, help_text="Masalan: 5-A (raqam, chiziqcha, lotin bosh harfi)",
        validators=[RegexValidator(r"^([1-9]|1[01])-[A-Z]$",
                                   "Sinf nomi «5-A» ko'rinishida bo'lsin: 1–11, chiziqcha, lotin bosh harfi.")])
    rahbar = models.ForeignKey(Oqituvchi, verbose_name="Sinf rahbari",
                               on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Sinf"
        verbose_name_plural = "Sinflar"
        # "10-A" ni "2-A" dan keyin qo'yish uchun: chiziqchagacha bo'lgan qismni
        # songa aylantirib saralaymiz. Matn sifatida saralansa, 1, 10, 11, 2... bo'lardi.
        ordering = [
            Cast(Left("nomi", StrIndex("nomi", Value("-")) - 1), models.IntegerField()),
            "nomi",
        ]

    def __str__(self):
        return self.nomi

    @property
    def raqam(self):
        """'10-B' -> 10. Sinflarni to'g'ri tartibda saralash uchun."""
        try:
            return int(self.nomi.split("-")[0])
        except ValueError:
            return 0


class Oquvchi(models.Model):
    """Maktab o'quvchisi. Ma'lumotlar faqat admin panelda ko'rinadi, saytda emas."""

    JINSLAR = [("o", "O'g'il bola"), ("q", "Qiz bola")]

    familiya = models.CharField("Familiya", max_length=60)
    ism = models.CharField("Ism", max_length=60)
    otasining_ismi = models.CharField("Otasining ismi", max_length=60, blank=True)
    # PROTECT: sinfni o'chirib yuborsangiz, ichidagi o'quvchilar ham o'chib
    # ketmasin. Avval o'quvchilarni boshqa sinfga o'tkazish kerak bo'ladi.
    sinf = models.ForeignKey(Sinf, verbose_name="Sinf", on_delete=models.PROTECT,
                             related_name="oquvchilar")
    jinsi = models.CharField("Jinsi", max_length=1, choices=JINSLAR, blank=True)
    tugilgan_sana = models.DateField("Tug'ilgan sana", null=True, blank=True)
    ota_ona_telefon = models.CharField("Ota-ona telefoni", max_length=20, blank=True)
    faol = models.BooleanField("Maktabda o'qiydi", default=True,
                               help_text="Boshqa maktabga ketgan bo'lsa, belgini olib tashlang "
                                         "(o'chirmasdan, tarixi saqlanib qoladi)")
    qoshilgan = models.DateTimeField("Bazaga qo'shilgan", auto_now_add=True)

    class Meta:
        verbose_name = "O'quvchi"
        verbose_name_plural = "O'quvchilar"
        ordering = ["familiya", "ism"]

    def __str__(self):
        return f"{self.fish} ({self.sinf})"

    @property
    def fish(self):
        """Familiya, ism, otasining ismi: hujjatlardagi tartibda."""
        return " ".join(filter(None, [self.familiya, self.ism, self.otasining_ismi]))


class Dars(models.Model):
    KUNLAR = [
        (1, "Dushanba"),
        (2, "Seshanba"),
        (3, "Chorshanba"),
        (4, "Payshanba"),
        (5, "Juma"),
        (6, "Shanba"),
    ]

    sinf = models.ForeignKey(Sinf, verbose_name="Sinf", on_delete=models.CASCADE,
                             related_name="darslar")
    kun = models.PositiveSmallIntegerField("Kun", choices=KUNLAR)
    soat = models.PositiveSmallIntegerField("Nechanchi dars", help_text="1 dan 7 gacha")
    fan = models.CharField("Fan", max_length=100)
    oqituvchi = models.ForeignKey(Oqituvchi, verbose_name="O'qituvchi",
                                  on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Dars"
        verbose_name_plural = "Dars jadvali"
        ordering = ["sinf", "kun", "soat"]
        # bitta sinfda bir kunning bir soatida ikkita dars bo'lmaydi
        constraints = [
            models.UniqueConstraint(fields=["sinf", "kun", "soat"], name="dars_takrorlanmasin"),
        ]

    def __str__(self):
        return f"{self.sinf} — {self.get_kun_display()}, {self.soat}-dars: {self.fan}"


class Ariza(models.Model):
    """Ota-onaning farzandini maktabga (sinfga) qabul qilish haqidagi arizasi."""

    HOLATLAR = [
        ("yangi", "Yangi"),
        ("korilmoqda", "Ko'rib chiqilmoqda"),
        ("joylashtirildi", "Sinfga joylashtirildi"),
        ("rad", "Rad etildi"),
    ]
    OCHIQ_HOLATLAR = ["yangi", "korilmoqda"]  # hali hal bo'lmagan arizalar
    SINF_RAQAMLARI = [(r, f"{r}-sinf") for r in range(1, 12)]

    # --- Farzand haqida ---
    bola_ism = models.CharField("Farzandning F.I.Sh.", max_length=150)
    tugilgan_sana = models.DateField("Tug'ilgan sanasi")
    sinf_raqami = models.PositiveSmallIntegerField("Qaysi sinfga", choices=SINF_RAQAMLARI)
    oldingi_maktab = models.CharField("Hozir qaysi maktabda o'qiydi", max_length=150, blank=True,
                                      help_text="1-sinfga kirayotgan bo'lsa, bo'sh qoldiring")

    # --- Ota-ona haqida ---
    ota_ona_ism = models.CharField("Ota-ona (vasiy) F.I.Sh.", max_length=150)
    telefon = models.CharField("Telefon", max_length=20)
    manzil = models.CharField("Yashash manzili", max_length=200,
                              help_text="Mahalla, ko'cha, uy raqami")
    izoh = models.TextField("Qo'shimcha izoh", blank=True)
    rozilik = models.BooleanField("Shaxsiy ma'lumotlarni qayta ishlashga rozilik", default=False)

    # --- Ma'muriyat to'ldiradi ---
    holat = models.CharField("Holati", max_length=20, choices=HOLATLAR, default="yangi")
    biriktirilgan_sinf = models.ForeignKey(Sinf, verbose_name="Joylashtirilgan sinf",
                                           on_delete=models.SET_NULL, null=True, blank=True)
    mamuriyat_izohi = models.TextField("Ma'muriyat izohi", blank=True,
                                       help_text="Faqat admin panelda ko'rinadi")
    yuborilgan = models.DateTimeField("Yuborilgan vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Ariza"
        verbose_name_plural = "Qabul arizalari"
        ordering = ["-yuborilgan"]

    def __str__(self):
        return f"№ {self.raqam}: {self.bola_ism} ({self.sinf_raqami}-sinf)"

    @property
    def raqam(self):
        """Ota-onaga ko'rsatiladigan raqam, masalan 2026-0007."""
        if not self.pk:
            return ""
        yil = (self.yuborilgan or timezone.now()).year
        return f"{yil}-{self.pk:04d}"

    def clean(self):
        """Model darajasidagi tekshiruv: admin panelda ham, formada ham ishlaydi."""
        if self.holat == "joylashtirildi":
            if not self.biriktirilgan_sinf:
                raise ValidationError({"biriktirilgan_sinf":
                                       "Sinfga joylashtirish uchun qaysi sinf ekanini tanlang."})
            if self.biriktirilgan_sinf.raqam != self.sinf_raqami:
                raise ValidationError({"biriktirilgan_sinf":
                                       f"Ota-ona {self.sinf_raqami}-sinfga ariza bergan, "
                                       f"siz esa {self.biriktirilgan_sinf} ni tanladingiz."})


class Xabar(models.Model):
    """Aloqa sahifasidagi formadan kelgan xabarlar."""

    ism = models.CharField("Ismingiz", max_length=100)
    telefon = models.CharField("Telefon", max_length=20)
    matn = models.TextField("Xabar")
    yuborilgan = models.DateTimeField("Yuborilgan vaqt", auto_now_add=True)
    oqilgan = models.BooleanField("O'qildi", default=False)

    class Meta:
        verbose_name = "Xabar"
        verbose_name_plural = "Kelgan xabarlar"
        ordering = ["-yuborilgan"]

    def __str__(self):
        return f"{self.ism}: {self.matn[:40]}"
