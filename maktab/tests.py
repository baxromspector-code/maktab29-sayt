"""
Testlar: python manage.py test

Django test uchun alohida bo'sh baza yaratadi, shuning uchun asl ma'lumotlarga tegmaydi.
"""
from datetime import date
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db.models import Count
from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from .models import Ariza, Dars, Sinf, Xabar, Yangilik


class SahifalarTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("namuna", stdout=StringIO())  # chiqishni ekranga yozmaydi

    def test_hamma_sahifalar_ochiladi(self):
        for nom in ["bosh", "haqida", "yangiliklar", "oqituvchilar", "jadval", "aloqa"]:
            with self.subTest(sahifa=nom):
                javob = self.client.get(reverse(f"maktab:{nom}"))
                self.assertEqual(javob.status_code, 200)

    def test_bosh_sahifada_3_ta_yangilik(self):
        javob = self.client.get(reverse("maktab:bosh"))
        self.assertEqual(len(javob.context["yangiliklar"]), 3)

    def test_yangilik_sahifasi(self):
        y = Yangilik.objects.first()
        javob = self.client.get(y.get_absolute_url())
        # Django ' belgisini HTMLda &#x27; qilib yozadi, shuning uchun biz ham escape qilamiz
        self.assertContains(javob, escape(y.sarlavha))

    def test_yashirin_yangilik_404(self):
        y = Yangilik.objects.first()
        y.chop_etilgan = False
        y.save()
        javob = self.client.get(y.get_absolute_url())
        self.assertEqual(javob.status_code, 404)

    def test_jadval_sinf_tanlash(self):
        javob = self.client.get(reverse("maktab:jadval"), {"sinf": "9-A"})
        self.assertEqual(javob.context["tanlangan"], Sinf.objects.get(nomi="9-A"))
        self.assertEqual(len(javob.context["kunlar"]), 6)

    def test_jadval_sinflar_tartibi(self):
        # 10- va 11-sinflar ro'yxat oxirida bo'lishi kerak (matn bo'yicha saralansa boshida bo'lardi)
        javob = self.client.get(reverse("maktab:jadval"))
        nomlar = [s.nomi for s in javob.context["sinflar"]]
        self.assertEqual(nomlar[:4], ["1-A", "1-B", "1-V", "2-A"])
        self.assertEqual(nomlar[-1], "11-V")
        self.assertEqual(len(javob.context["parallellar"]), 11)  # 1-sinfdan 11-sinfgacha

    def test_33_ta_sinf(self):
        self.assertEqual(Sinf.objects.count(), 33)

    def test_oqituvchi_bir_vaqtda_ikki_sinfda_emas(self):
        # bitta kun + soat + o'qituvchi juftligi bir martadan ortiq uchramasligi kerak
        takror = (Dars.objects.exclude(oqituvchi=None)
                  .values("kun", "soat", "oqituvchi")
                  .annotate(n=Count("id")).filter(n__gt=1))
        self.assertEqual(takror.count(), 0)

    def test_kichik_sinflarda_darslar_kam(self):
        # 1-sinfda kuniga 4 ta, 11-sinfda 6 ta dars
        self.assertEqual(Dars.objects.filter(sinf__nomi="1-A", kun=1).count(), 4)
        self.assertEqual(Dars.objects.filter(sinf__nomi="11-A", kun=1).count(), 6)


class AloqaFormaTest(TestCase):
    def test_togri_xabar_saqlanadi(self):
        javob = self.client.post(reverse("maktab:aloqa"), {
            "ism": "Aziz", "telefon": "+998 90 123 45 67", "matn": "Salom!",
        }, follow=True)
        self.assertEqual(Xabar.objects.count(), 1)
        self.assertContains(javob, "Xabaringiz yuborildi")

    def test_notogri_telefon(self):
        javob = self.client.post(reverse("maktab:aloqa"), {
            "ism": "Aziz", "telefon": "123", "matn": "Salom!",
        })
        self.assertEqual(Xabar.objects.count(), 0)
        self.assertContains(javob, "Telefon raqamini to")

    def test_bosh_maydonlar(self):
        self.client.post(reverse("maktab:aloqa"), {"ism": "", "telefon": "", "matn": ""})
        self.assertEqual(Xabar.objects.count(), 0)


class ArizaTest(TestCase):
    def togri_ariza(self, **ozgarish):
        """To'g'ri to'ldirilgan ariza; testda kerakli maydonni o'zgartirib ishlatamiz."""
        bugun = date.today()
        data = {
            "bola_ism": "Karimov Aziz Botirovich",
            "tugilgan_sana": date(bugun.year - 7, 3, 15).isoformat(),
            "sinf_raqami": "1",
            "oldingi_maktab": "",
            "ota_ona_ism": "Karimov Botir",
            "telefon": "+998 90 123 45 67",
            "manzil": "Navro'z mahallasi, 5-uy",
            "izoh": "",
            "rozilik": "on",
        }
        data.update(ozgarish)
        return data

    def test_sahifa_ochiladi(self):
        self.assertEqual(self.client.get(reverse("maktab:ariza")).status_code, 200)

    def test_togri_ariza_saqlanadi_va_raqam_chiqadi(self):
        javob = self.client.post(reverse("maktab:ariza"), self.togri_ariza(), follow=True)
        ariza = Ariza.objects.get()
        self.assertEqual(ariza.holat, "yangi")
        self.assertRedirects(javob, reverse("maktab:ariza_yuborildi"))
        self.assertContains(javob, ariza.raqam)

    def test_notogri_telefon(self):
        self.client.post(reverse("maktab:ariza"), self.togri_ariza(telefon="123"))
        self.assertEqual(Ariza.objects.count(), 0)

    def test_kelajakdagi_sana(self):
        ertaga = date.fromordinal(date.today().toordinal() + 1).isoformat()
        javob = self.client.post(reverse("maktab:ariza"), self.togri_ariza(tugilgan_sana=ertaga))
        self.assertEqual(Ariza.objects.count(), 0)
        self.assertContains(javob, "kelajakda")

    def test_rozilik_berilmasa_yuborilmaydi(self):
        data = self.togri_ariza()
        del data["rozilik"]  # belgilanmagan checkbox POST'da umuman kelmaydi
        self.client.post(reverse("maktab:ariza"), data)
        self.assertEqual(Ariza.objects.count(), 0)

    def test_takror_ariza_oshkor_qilinmaydi_admin_belgilaydi(self):
        # Sayt "bu bola uchun ariza bor" demaydi: ikkinchisi ham oddiy qabul qilinadi
        self.client.post(reverse("maktab:ariza"), self.togri_ariza())
        javob = self.client.post(reverse("maktab:ariza"), self.togri_ariza())
        self.assertRedirects(javob, reverse("maktab:ariza_yuborildi"))
        self.assertEqual(Ariza.objects.count(), 2)
        # Adminda esa ikkalasi ham "Takror?" deb belgilanadi
        from django.contrib.admin.sites import site
        ma = site._registry[Ariza]
        self.assertTrue(all(ma.takror(a) for a in ma.get_queryset(None)))

    def test_yuborildi_sahifasi_arizasiz_formaga_qaytaradi(self):
        javob = self.client.get(reverse("maktab:ariza_yuborildi"))
        self.assertRedirects(javob, reverse("maktab:ariza"))

    def test_joylashtirishda_sinf_majburiy_va_mos_bolishi_kerak(self):
        call_command("namuna", stdout=StringIO())
        ariza = Ariza.objects.create(
            bola_ism="Test Bola", tugilgan_sana=date(2019, 1, 1), sinf_raqami=1,
            ota_ona_ism="Test", telefon="901234567", manzil="Test", rozilik=True,
            holat="joylashtirildi",
        )
        with self.assertRaises(ValidationError):  # sinf tanlanmagan
            ariza.full_clean()
        ariza.biriktirilgan_sinf = Sinf.objects.get(nomi="5-A")
        with self.assertRaises(ValidationError):  # 1-sinfga ariza, 5-A tanlangan
            ariza.full_clean()
        ariza.biriktirilgan_sinf = Sinf.objects.get(nomi="1-B")
        ariza.full_clean()  # endi xato yo'q


class SalomatlikTest(TestCase):
    def test_ping_ok(self):
        javob = self.client.get(reverse("maktab:salomatlik"))
        self.assertEqual(javob.status_code, 200)
        self.assertEqual(javob.content, b"ok")
