"""
Testlar: python manage.py test

Django test uchun alohida bo'sh baza yaratadi, shuning uchun asl ma'lumotlarga tegmaydi.
"""
from datetime import date
from io import BytesIO, StringIO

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
        self.assertContains(javob, "Telefon raqamini tō")

    def test_bosh_maydonlar(self):
        self.client.post(reverse("maktab:aloqa"), {"ism": "", "telefon": "", "matn": ""})
        self.assertEqual(Xabar.objects.count(), 0)


class ArizaTest(TestCase):
    def togri_ariza(self, **ozgarish):
        """To'g'ri to'ldirilgan ariza; testda kerakli maydonni o'zgartirib ishlatamiz."""
        bugun = date.today()
        data = {
            "bola_ism": "Karimov Aziz Botiroviç",
            "tugilgan_sana": date(bugun.year - 7, 3, 15).isoformat(),
            "sinf_raqami": "1",
            "oldingi_maktab": "",
            "ota_ona_ism": "Karimov Botir",
            "telefon": "+998 90 123 45 67",
            "manzil": "Navrōz mahallasi, 5-uy",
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


# ---------------------------------------------------------------- O'quvchilar

from django.contrib.auth.models import User  # noqa: E402
from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402

from .models import Oquvchi  # noqa: E402
from .oquvchi_import import sinf_nomi  # noqa: E402


def xlsx_yasash(varaqlar):
    """{varaq_nomi: [qatorlar]} -> .xlsx fayl baytlari (testlar uchun)."""
    from openpyxl import Workbook
    kitob = Workbook()
    kitob.remove(kitob.active)
    for nomi, qatorlar in varaqlar.items():
        varaq = kitob.create_sheet(nomi)
        for q in qatorlar:
            varaq.append(q)
    oqim = BytesIO()
    kitob.save(oqim)
    return oqim.getvalue()


class SinfNomiTest(TestCase):
    def test_har_xil_yozilishlar(self):
        self.assertEqual(sinf_nomi("5-A"), "5-A")
        self.assertEqual(sinf_nomi("5 «а»"), "5-A")
        self.assertEqual(sinf_nomi("10b"), "10-B")
        self.assertEqual(sinf_nomi("7-В sinf"), "7-V")   # kirill В -> V
        self.assertEqual(sinf_nomi("11 \"Б\" класс"), "11-B")
        self.assertIsNone(sinf_nomi("Jami"))
        self.assertIsNone(sinf_nomi("15-A"))
        self.assertIsNone(sinf_nomi("5-Ё"))


class OquvchiAdminTest(TestCase):
    def setUp(self):
        for nomi in ["5-A", "5-B", "6-A"]:
            Sinf.objects.create(nomi=nomi)
        self.admin = User.objects.create_superuser("direktor", "d@example.uz", "sinov-parol-123")
        self.client.force_login(self.admin)
        self.url = reverse("admin:maktab_oquvchi_yuklash")

    def yukla(self, nomi, baytlar, **qoshimcha):
        return self.client.post(self.url, {"fayl": SimpleUploadedFile(nomi, baytlar), **qoshimcha})

    def tasdiqla(self):
        return self.client.post(self.url, {"tasdiqlash": "1"})

    def test_fish_va_sinf_ustunli_excel(self):
        fayl = xlsx_yasash({"Rōyxat": [
            ["29-maktab ōquvçilari"],                       # sarlavhadan oldingi qator
            ["№", "F.I.Sh.", "Sinf", "Tuğilgan sana", "Jinsi"],
            [1, "Karimov Aziz Botir ōğli", "5-A", date(2014, 3, 12), "ōğil"],
            [2, "Rahimova Malika Anvar qizi", "5 «б»", "01.09.2014", "qiz"],
            [3, "Toşmatov Sardor", "6-A", None, None],
            [None, None, None, None, None],                    # bo'sh qator
        ]})
        javob = self.yukla("royxat.xlsx", fayl)
        self.assertContains(javob, "qōşişga tayyor")
        self.assertEqual(Oquvchi.objects.count(), 0)           # tasdiqlanmaguncha bazaga yozilmaydi
        self.tasdiqla()
        self.assertEqual(Oquvchi.objects.count(), 3)
        aziz = Oquvchi.objects.get(ism="Aziz")
        self.assertEqual((aziz.familiya, aziz.otasining_ismi, aziz.sinf.nomi, aziz.jinsi),
                         ("Karimov", "Botir ōğli", "5-A", "o"))
        self.assertEqual(aziz.tugilgan_sana, date(2014, 3, 12))
        self.assertEqual(Oquvchi.objects.get(ism="Malika").sinf.nomi, "5-B")

    def test_har_sinf_alohida_varaqda_kirill_sarlavha(self):
        fayl = xlsx_yasash({
            "5-А": [["Фамилия", "Имя", "Отчество"], ["Алиев", "Бобур", "Акмалович"]],
            "6 A": [["Фамилия", "Имя", "Отчество"], ["Ким", "Анна", ""]],
        })
        self.yukla("sinflar.xlsx", fayl)
        self.tasdiqla()
        self.assertEqual(Oquvchi.objects.get(familiya="Алиев").sinf.nomi, "5-A")
        self.assertEqual(Oquvchi.objects.get(familiya="Ким").sinf.nomi, "6-A")

    def test_csv_windows1251_nuqtali_vergul(self):
        matn = "Фамилия;Имя;Класс\nИванов;Пётр;5-А\nПетрова;Анна;5-Б\n"
        self.yukla("royxat.csv", matn.encode("cp1251"))
        self.tasdiqla()
        self.assertEqual(Oquvchi.objects.count(), 2)

    def test_qayta_yuklashda_takrorlar_otkazib_yuboriladi(self):
        fayl = xlsx_yasash({"R": [["F.I.Sh.", "Sinf"], ["Karimov Aziz", "5-A"], ["Karimov Aziz", "5-A"]]})
        self.yukla("a.xlsx", fayl)
        self.tasdiqla()
        self.assertEqual(Oquvchi.objects.count(), 1)           # fayl ichidagi takror ham
        javob = self.yukla("a.xlsx", fayl)
        self.assertContains(javob, "allaqaçon bor")
        self.assertNotContains(javob, "Tasdiqlaş:")
        self.assertEqual(Oquvchi.objects.count(), 1)

    def test_bir_sinfda_adash_ikki_bola_tashlanmaydi(self):
        fayl = xlsx_yasash({"R": [["F.I.Sh.", "Sinf", "Tuğilgan sana"],
                                  ["Karimov Aziz Botir ōğli", "5-A", "12.03.2014"],
                                  ["Karimov Aziz Botir ōğli", "5-A", "05.11.2014"]]})
        self.yukla("a.xlsx", fayl)
        self.tasdiqla()
        self.assertEqual(Oquvchi.objects.count(), 2)

    def test_yoq_sinf_va_xatoli_qator(self):
        fayl = xlsx_yasash({"R": [["F.I.Sh.", "Sinf"], ["Karimov Aziz", "5-G"], ["Faqatfamiliya", "5-A"],
                                  ["Valiyev Ali", "nima"]]})
        javob = self.yukla("a.xlsx", fayl)
        self.assertContains(javob, "5-G")
        self.assertContains(javob, "familiya yoki ism yetişmayapti")
        self.assertContains(javob, "sinfni tuşunib bōlmadi")
        self.assertNotContains(javob, "Tasdiqlaş:")           # yo'q sinf bor, belgisiz saqlanmaydi
        self.yukla("a.xlsx", fayl, sinf_yaratish="on")
        self.tasdiqla()
        self.assertTrue(Sinf.objects.filter(nomi="5-G").exists())
        self.assertEqual(Oquvchi.objects.count(), 1)

    def test_excelga_formula_tushmaydi(self):
        Oquvchi.objects.create(familiya="=HYPERLINK(\"http://x\")", ism="Aziz",
                               sinf=Sinf.objects.get(nomi="5-A"), ota_ona_telefon="+998901234567")
        javob = self.client.post(reverse("admin:maktab_oquvchi_changelist"), {
            "action": "excelga_yuklab_olish", "_selected_action": list(Oquvchi.objects.values_list("pk", flat=True))})
        from openpyxl import load_workbook
        varaq = load_workbook(BytesIO(javob.content)).active
        self.assertTrue(str(varaq["B2"].value).startswith("'="))
        self.assertEqual(varaq["H2"].value, "'+998901234567")

    def test_faqat_korish_huquqli_xodim_sinfni_ozgartira_olmaydi(self):
        from django.contrib.auth.models import Permission
        xodim = User.objects.create_user("kotiba", password="sinov-parol-456", is_staff=True)
        xodim.user_permissions.add(Permission.objects.get(codename="view_oquvchi"))
        a5 = Sinf.objects.get(nomi="5-A")
        o = Oquvchi.objects.create(familiya="Karimov", ism="Aziz", sinf=a5)
        self.client.force_login(xodim)
        self.client.post(reverse("admin:maktab_oquvchi_changelist"), {
            "action": "sinfga_otkazish", "_selected_action": [o.pk], "yangi_sinf": Sinf.objects.get(nomi="6-A").pk})
        o.refresh_from_db()
        self.assertEqual(o.sinf, a5)
        self.assertEqual(self.client.get(self.url).status_code, 403)   # yuklash ham yopiq

    def test_buzuq_xlsx(self):
        javob = self.yukla("royxat.xlsx", b"bu zip emas")
        self.assertContains(javob, "haqiqiy .xlsx fayl emas")

    def test_notogri_fayl_turi(self):
        javob = self.yukla("royxat.docx", b"salom")
        self.assertContains(javob, "Faqat .xlsx yoki .csv")

    def test_filtr_qidiruv_va_amallar(self):
        a5, b5, a6 = (Sinf.objects.get(nomi=n) for n in ["5-A", "5-B", "6-A"])
        Oquvchi.objects.create(familiya="Karimov", ism="Aziz", sinf=a5)
        Oquvchi.objects.create(familiya="Karimova", ism="Zuhra", sinf=b5)
        Oquvchi.objects.create(familiya="Aliyev", ism="Aziz", sinf=a6)
        ruyxat = reverse("admin:maktab_oquvchi_changelist")

        javob = self.client.get(ruyxat, {"parallel": "5"})          # 5-sinflar
        self.assertContains(javob, "Karimova")
        self.assertNotContains(javob, "Aliyev")
        javob = self.client.get(ruyxat, {"q": "Karimov Aziz"})       # ikki so'z bilan qidiruv
        self.assertEqual(javob.context["cl"].result_count, 1)

        self.client.post(ruyxat, {"action": "sinfga_otkazish", "_selected_action": [
            o.pk for o in Oquvchi.objects.filter(sinf=a5)], "yangi_sinf": a6.pk})
        self.assertEqual(Oquvchi.objects.filter(sinf=a6).count(), 2)

        javob = self.client.post(ruyxat, {"action": "excelga_yuklab_olish",
                                          "_selected_action": list(Oquvchi.objects.values_list("pk", flat=True))})
        self.assertIn("spreadsheetml", javob["Content-Type"])
        from openpyxl import load_workbook
        varaq = load_workbook(BytesIO(javob.content)).active
        self.assertEqual(varaq.max_row, 4)                          # sarlavha + 3 o'quvchi

    def test_sinf_nomi_formati(self):
        for yomon in ["5A", "12-A", "5-a", "5-АБ"]:
            with self.assertRaises(ValidationError):
                Sinf(nomi=yomon).full_clean()
        Sinf(nomi="7-G").full_clean()

    def test_sinfni_oquvchilari_bilan_ochirib_bolmaydi(self):
        from django.db.models import ProtectedError
        Oquvchi.objects.create(familiya="Karimov", ism="Aziz", sinf=Sinf.objects.get(nomi="5-A"))
        with self.assertRaises(ProtectedError):
            Sinf.objects.get(nomi="5-A").delete()

    def test_bosh_sahifadagi_son_bazadan(self):
        self.client.logout()
        self.assertContains(self.client.get("/"), "<b>1033</b>")    # baza bo'sh: settings'dagi son
        Oquvchi.objects.create(familiya="Karimov", ism="Aziz", sinf=Sinf.objects.get(nomi="5-A"))
        self.assertContains(self.client.get("/"), "<b>1</b>")

    def test_begona_odam_yuklash_sahifasiga_kira_olmaydi(self):
        self.client.logout()
        javob = self.client.get(self.url)
        self.assertEqual(javob.status_code, 302)
        self.assertIn("/admin/login/", javob["Location"])


class AdminKorinishTest(TestCase):
    def test_kirish_sahifasi_ozbekcha_va_bezakli(self):
        javob = self.client.get(reverse("admin:login"))
        self.assertContains(javob, "jurnal-muqova")
        self.assertContains(javob, 'value="Kiriş"')
        self.assertContains(javob, "maktab/admin")          # bizning CSS ulangan
        self.assertNotContains(javob, "dark_mode.css")       # tungi rejim o'chirilgan

    def test_notogri_parol_xabari(self):
        javob = self.client.post(reverse("admin:login"), {"username": "yoq", "password": "yoq"})
        self.assertContains(javob, "Login yoki parol notōğri")

    def test_maktab_bolimi_birinchi_va_oquvchilar_tepada(self):
        self.client.force_login(User.objects.create_superuser("direktor_t", "", "sinov-parol-789"))
        ilovalar = self.client.get(reverse("admin:index")).context["app_list"]
        self.assertEqual(ilovalar[0]["app_label"], "maktab")
        self.assertEqual(ilovalar[0]["models"][0]["object_name"], "Oquvchi")
        javob = self.client.get(reverse("admin:maktab_oquvchi_changelist"))
        self.assertContains(javob, "Ōquvçi rōyxati")   # loyiha tarjimasi ishlaydi


class AlifboTest(TestCase):
    def test_yangi_va_eski(self):
        from .alifbo import eski_alifbo, yangi_alifbo
        self.assertEqual(yangi_alifbo("O'quvchilar ro'yxati, shahar choyxonasi"), "Ōquvçilar rōyxati, şahar çoyxonasi")
        self.assertEqual(yangi_alifbo("G‘alaba, SHANBA"), "Ğalaba, ŞANBA")
        self.assertEqual(yangi_alifbo("Is'hoq &shy; ma'lumot"), "Is'hoq &shy; ma'lumot")   # tutuq va HTML tegilmaydi
        self.assertEqual(eski_alifbo("Ōquvçi şahar"), "O'quvchi shahar")


class RasmKichraytirishTest(TestCase):
    def test_katta_telefon_surati_kichrayadi(self):
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from PIL import Image
        katta = BytesIO()
        Image.effect_noise((4000, 3000), 60).convert("RGB").save(katta, "JPEG", quality=95)
        self.assertGreater(len(katta.getvalue()), 1_000_000)
        with tempfile.TemporaryDirectory() as papka, override_settings(MEDIA_ROOT=papka):
            y = Yangilik.objects.create(sarlavha="Sinov", slug="sinov-rasm", qisqacha="q", matn="m",
                                        rasm=SimpleUploadedFile("telefon.HEIC.jpg", katta.getvalue(), "image/jpeg"))
            with Image.open(y.rasm.path) as r:
                self.assertEqual(max(r.size), 1600)
            self.assertLess(y.rasm.size, len(katta.getvalue()) // 2)
            y.rasm.close()

    def test_kichik_rasm_ozgarmaydi(self):
        from .rasm import kichraytir
        from PIL import Image
        kichik = BytesIO()
        Image.new("RGB", (400, 300), "white").save(kichik, "JPEG")
        kichik.size = len(kichik.getvalue())
        self.assertIsNone(kichraytir(kichik))


class RasmBombaTest(TestCase):
    def test_juda_katta_olchamli_rasm_rad_etiladi(self):
        from django.core.exceptions import ValidationError as VE
        from PIL import Image
        from .rasm import piksel_tekshir
        fayl = BytesIO()
        Image.new("1", (9000, 9000)).save(fayl, "PNG")     # fayli kichik, ochilganda 81 MP
        self.assertLess(len(fayl.getvalue()), 100_000)
        with self.assertRaises(VE):
            piksel_tekshir(fayl)


class XaritaTest(TestCase):
    def test_aloqa_va_bosh_sahifada_xarita(self):
        for url in [reverse("maktab:aloqa"), reverse("maktab:bosh")]:
            javob = self.client.get(url)
            self.assertContains(javob, 'data-src="https://www.openstreetmap.org/export/embed.html')
            self.assertContains(javob, "geo:39.877573,64.294395")
            self.assertContains(javob, "yandex.uz/maps/?pt=64.294395,39.877573")
            self.assertContains(javob, "Romitan tumani")

    def test_nuqta_berilmasa_xarita_chiqmaydi(self):
        from django.conf import settings
        from django.test import override_settings
        bez = {k: v for k, v in settings.MAKTAB.items() if k != "xarita"}
        with override_settings(MAKTAB=bez):
            self.assertNotContains(self.client.get(reverse("maktab:aloqa")), 'class="xarita"')


class HududTest(TestCase):
    def test_hudud_sarlavha_va_nomda(self):
        javob = self.client.get(reverse("maktab:bosh"))
        self.assertContains(javob, "<title>Buxoro viloyati Romitan tumani 29-sonli")
        self.assertContains(javob, '<p class="muqova-hudud">Buxoro viloyati, Romitan tumani</p>')
        self.assertContains(self.client.get(reverse("admin:login")), "Buxoro viloyati, Romitan tumani")


class AdminQulaylikTest(TestCase):
    def setUp(self):
        for nomi in ["5-A", "5-B", "6-A", "7-A"]:
            Sinf.objects.create(nomi=nomi)
        for f, s in [("Karimov", "5-A"), ("Aliyev", "5-B"), ("Valiyev", "6-A")]:
            Oquvchi.objects.create(familiya=f, ism="Aziz", sinf=Sinf.objects.get(nomi=s))
        self.client.force_login(User.objects.create_superuser("t", "", "sinov-parol-777"))

    def test_bosh_sahifa_hisoboti(self):
        Ariza.objects.create(bola_ism="Bola", tugilgan_sana=date(2019, 1, 1), sinf_raqami=1,
                             ota_ona_ism="Ota", telefon="+998901112233", manzil="m", rozilik=True)
        stat = {k["nom"]: k for k in self.client.get(reverse("admin:index")).context["statistika"]}
        self.assertEqual(stat["ōquvçi"]["son"], 3)
        self.assertEqual(stat["yangi ariza"]["son"], 1)
        self.assertIn("holat__exact=yangi", stat["yangi ariza"]["havola"])
        self.assertIn("1 tasida", stat["sinf"]["izoh"])            # 7-A da o'quvchi yo'q

    def test_filtr_tugmachalari_va_parallel(self):
        url = reverse("admin:maktab_oquvchi_changelist")
        javob = self.client.get(url, {"parallel": "5"})
        self.assertContains(javob, 'class="filtr-chiplar"')
        self.assertContains(javob, "5-sinf (2)")                    # facet soni
        self.assertContains(javob, "5-A (1)")
        self.assertNotContains(javob, "6-A (")                      # boshqa parallel sinfi chiqmaydi
        self.assertNotContains(javob, "7-A (")                      # o'quvchisiz sinf chiqmaydi
        self.assertContains(javob, 'class="sinf-belgi"')

    def test_ariza_holat_belgisi(self):
        Ariza.objects.create(bola_ism="Bola", tugilgan_sana=date(2019, 1, 1), sinf_raqami=1, holat="rad",
                             ota_ona_ism="Ota", telefon="+998901112233", manzil="m", rozilik=True)
        self.assertContains(self.client.get(reverse("admin:maktab_ariza_changelist")), 'class="holat holat-rad"')


class HisobotHuquqTest(TestCase):
    def test_huquqsiz_xodim_kartochkani_kormaydi(self):
        from django.contrib.auth.models import Permission
        xodim = User.objects.create_user("muharrir", password="sinov-parol-888", is_staff=True)
        xodim.user_permissions.add(Permission.objects.get(codename="view_yangilik"))
        self.client.force_login(xodim)
        self.assertEqual(self.client.get(reverse("admin:index")).context["statistika"], [])
        xodim.user_permissions.add(Permission.objects.get(codename="view_ariza"))
        xodim = User.objects.get(pk=xodim.pk)                       # huquqlar keshini yangilash
        self.client.force_login(xodim)
        nomlar = [k["nom"] for k in self.client.get(reverse("admin:index")).context["statistika"]]
        self.assertEqual(nomlar, ["yangi ariza"])


class SoddaPanelTest(TestCase):
    def setUp(self):
        for nomi in ["2-A", "10-A", "10-B"]:
            Sinf.objects.create(nomi=nomi)
        Oquvchi.objects.create(familiya="Yusupov", ism="Ali", sinf=Sinf.objects.get(nomi="10-A"))
        Oquvchi.objects.create(familiya="Aliyev", ism="Vali", sinf=Sinf.objects.get(nomi="10-B"))
        Oquvchi.objects.create(familiya="Zokirov", ism="Sami", sinf=Sinf.objects.get(nomi="2-A"))
        self.client.force_login(User.objects.create_superuser("t", "", "sinov-parol-999"))
        self.url = reverse("admin:maktab_oquvchi_changelist")

    def tartib(self, **params):
        return [o.familiya for o in self.client.get(self.url, params).context["cl"].result_list]

    def test_odatiy_tartib_sinf_raqami_boyicha(self):
        self.assertEqual(self.tartib(), ["Zokirov", "Yusupov", "Aliyev"])     # 2-A, 10-A, 10-B

    def test_familiya_tartibi(self):
        javob = self.client.get(self.url)
        fam = next(t for t in javob.context["panel"]["tartiblar"] if t["nom"].startswith("Familiya"))
        o = fam["url"].split("o=")[1]
        self.assertEqual(self.tartib(o=o), ["Aliyev", "Yusupov", "Zokirov"])

    def test_parallel_tanlansa_sinflari_chiqadi(self):
        panel = self.client.get(self.url, {"parallel": "10"}).context["panel"]
        self.assertEqual([s["nom"] for s in panel["sinflar"]], ["10-A", "10-B"])
        self.assertEqual([p["nom"] for p in panel["parallellar"]], [2, 10])
        self.assertTrue(next(p for p in panel["parallellar"] if p["nom"] == 10)["tanlangan"])


class QidiruvTaklifTest(TestCase):
    def setUp(self):
        s = Sinf.objects.create(nomi="5-A")
        Oquvchi.objects.create(familiya="Karimov", ism="Aziz", sinf=s)
        Oquvchi.objects.create(familiya="Karimova", ism="Shahnoza", sinf=s)
        Oquvchi.objects.create(familiya="Aliyev", ism="Bekzod", otasining_ismi="Karim o'g'li", sinf=s)
        self.url = reverse("admin:maktab_oquvchi_taklif")

    def natija(self, q):
        return [n["fish"] for n in self.client.get(self.url, {"q": q}).json()["natijalar"]]

    def test_bosh_harflar_boyicha(self):
        self.client.force_login(User.objects.create_superuser("t", "", "sinov-parol-111"))
        self.assertEqual(self.natija("kar")[:2], ["Karimov Aziz", "Karimova Shahnoza"])
        self.assertIn("Aliyev Bekzod Karim o'g'li", self.natija("kar"))     # otasining ismi ham
        self.assertEqual(self.natija("kar az"), ["Karimov Aziz"])             # ikki so'z
        self.assertEqual(self.natija("Şahnoza"), ["Karimova Shahnoza"])       # yangi alifboda yozilsa ham
        self.assertEqual(self.natija(""), [])

    def test_begona_va_huquqsiz_kira_olmaydi(self):
        self.assertEqual(self.client.get(self.url, {"q": "kar"}).status_code, 302)   # login sahifasiga
        xodim = User.objects.create_user("x", password="sinov-parol-222", is_staff=True)
        self.client.force_login(xodim)
        self.assertEqual(self.client.get(self.url, {"q": "kar"}).status_code, 403)

    def test_royxat_sahifasida_skript_ulangan(self):
        self.client.force_login(User.objects.create_superuser("t", "", "sinov-parol-111"))
        javob = self.client.get(reverse("admin:maktab_oquvchi_changelist"))
        self.assertContains(javob, "admin_taklif.js")
        self.assertContains(javob, 'id="taklif-sozlama"')
