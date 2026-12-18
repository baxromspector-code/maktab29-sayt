from datetime import date

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.core.exceptions import PermissionDenied
from django.db.models import Case, Count, Exists, IntegerField, OuterRef, Q, Value, When
from django.db.models.functions import Concat, Left, LPad, StrIndex
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from . import oquvchi_import
from .alifbo import eski_alifbo
from .models import Ariza, Dars, Oqituvchi, Oquvchi, Sinf, Xabar, Yangilik

admin.site.site_header = "29-maktab boşqaruv paneli"
admin.site.site_title = "29-maktab"
admin.site.index_title = "Sayt bōlimlari"

# Bo'limlar tartibi: Django ularni alifbo bo'yicha qo'yadi, bizga esa eng ko'p
# ishlatiladiganlari tepada kerak. "Maktab" ilovasi birinchi, xodimlar oxirida.
BOLIMLAR_TARTIBI = ["Oquvchi", "Ariza", "Sinf", "Dars", "Oqituvchi", "Yangilik", "Xabar"]
_asl_royxat = admin.AdminSite.get_app_list


def _tartibli_royxat(self, request, app_label=None):
    ilovalar = _asl_royxat(self, request, app_label)
    ilovalar.sort(key=lambda a: a["app_label"] != "maktab")
    for ilova in ilovalar:
        if ilova["app_label"] == "maktab":
            ilova["models"].sort(key=lambda m: BOLIMLAR_TARTIBI.index(m["object_name"])
                                 if m["object_name"] in BOLIMLAR_TARTIBI else 99)
    return ilovalar


admin.AdminSite.get_app_list = _tartibli_royxat


def _statistika(request):
    """Admin bosh sahifasidagi qisqa hisobot: bir qarashda nima qilish kerakligi.

    Har bir kartochka faqat shu bo'limni ko'rish huquqi bor xodimga chiqadi:
    masalan, faqat yangiliklar bilan ishlaydigan xodim o'quvchilar sonini ko'rmaydi.
    """
    mumkin = lambda model: request.user.has_perm(f"maktab.view_{model}")
    roy = lambda nom, q="": reverse(f"admin:maktab_{nom}_changelist") + q
    faol = Oquvchi.objects.filter(faol=True)
    ogil, qiz = faol.filter(jinsi="o").count(), faol.filter(jinsi="q").count()
    jins_izoh = f"{ogil} ōğil, {qiz} qiz" if ogil + qiz else "maktabda ōqiyotganlar"
    bosh_sinflar = Sinf.objects.annotate(n=Count("oquvchilar")).filter(n=0).count()
    kartalar = [
        {"model": "oquvchi", "son": faol.count(), "nom": "ōquvçi", "izoh": jins_izoh,
         "havola": roy("oquvchi", "?faol__exact=1")},
        {"model": "ariza", "son": Ariza.objects.filter(holat="yangi").count(), "nom": "yangi ariza", "izoh": "kōrib çiqiş kerak",
         "havola": roy("ariza", "?holat__exact=yangi"), "muhim": True},
        {"model": "xabar", "son": Xabar.objects.filter(oqilgan=False).count(), "nom": "ōqilmagan xabar", "izoh": "«Aloqa» formasidan",
         "havola": roy("xabar", "?oqilgan__exact=0"), "muhim": True},
        {"model": "sinf", "son": Sinf.objects.count(), "nom": "sinf", "izoh": f"{bosh_sinflar} tasida ōquvçi yōq" if bosh_sinflar else "hammasida ōquvçi bor",
         "havola": roy("sinf")},
    ]
    return [k for k in kartalar if mumkin(k["model"])]


_asl_index = admin.AdminSite.index


def _index(self, request, extra_context=None):
    return _asl_index(self, request, {**(extra_context or {}), "statistika": _statistika(request)})


admin.AdminSite.index = _index


# ---------------------------------------------------------------- Filtrlar

CHIPLAR = "admin/maktab/filtr_chiplar.html"


class SinfFiltri(admin.RelatedFieldListFilter):
    """Aniq sinf: 1-A, 1-B ... tugmachalar; faqat o'quvchisi bor sinflar."""
    template = CHIPLAR

    def field_choices(self, field, request, model_admin):
        # har sinf bir marta (distinct); parallel tanlangan bo'lsa, faqat shu parallel sinflari
        sinflar = Sinf.objects.filter(pk__in=Oquvchi.objects.values("sinf_id"))
        parallel = request.GET.get("parallel")
        if parallel and parallel.isdigit():
            sinflar = sinflar.filter(nomi__startswith=f"{parallel}-")
        return [(s.pk, s.nomi) for s in sinflar]


class TugmachaFiltr(admin.ChoicesFieldListFilter):
    template = CHIPLAR


class TugmachaHaYoq(admin.BooleanFieldListFilter):
    template = CHIPLAR


@admin.register(Yangilik)
class YangilikAdmin(admin.ModelAdmin):
    list_display = ["sarlavha", "sana", "chop_etilgan"]
    list_editable = ["chop_etilgan"]           # ro'yxatning o'zida belgilash mumkin
    list_filter = ["chop_etilgan", "sana"]
    search_fields = ["sarlavha", "matn"]
    prepopulated_fields = {"slug": ["sarlavha"]}  # sarlavhadan slug avtomatik yoziladi
    date_hierarchy = "sana"


@admin.register(Oqituvchi)
class OqituvchiAdmin(admin.ModelAdmin):
    list_display = ["ism", "fan", "toifa", "tajriba", "tartib"]
    list_editable = ["tartib"]
    list_filter = ["toifa", "fan"]
    search_fields = ["ism", "fan"]


class DarsInline(admin.TabularInline):
    """Sinf sahifasining ichida darslarni jadval qilib tahrirlash."""
    model = Dars
    extra = 0
    autocomplete_fields = ["oqituvchi"]


@admin.register(Sinf)
class SinfAdmin(admin.ModelAdmin):
    list_display = ["nomi", "rahbar", "oquvchilar_soni"]
    search_fields = ["nomi"]
    inlines = [DarsInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _soni=Count("oquvchilar", filter=Q(oquvchilar__faol=True)))

    @admin.display(description="Ōquvçilar", ordering="_soni")
    def oquvchilar_soni(self, obj):
        # Bosilganda shu sinf o'quvchilari ro'yxati ochiladi
        manzil = reverse("admin:maktab_oquvchi_changelist") + f"?sinf__id__exact={obj.pk}"
        return format_html('<a href="{}">{} nafar</a>', manzil, obj._soni)


@admin.register(Dars)
class DarsAdmin(admin.ModelAdmin):
    list_display = ["sinf", "kun", "soat", "fan", "oqituvchi"]
    list_filter = ["sinf", "kun"]
    search_fields = ["fan"]


@admin.register(Xabar)
class XabarAdmin(admin.ModelAdmin):
    list_display = ["ism", "telefon", "yuborilgan", "oqilgan"]
    list_editable = ["oqilgan"]
    list_filter = [("oqilgan", TugmachaHaYoq)]
    show_facets = admin.ShowFacets.ALWAYS
    readonly_fields = ["ism", "telefon", "matn", "yuborilgan"]  # xabarni o'zgartirib bo'lmaydi


@admin.register(Ariza)
class ArizaAdmin(admin.ModelAdmin):
    list_display = ["raqam", "bola_ism", "sinf_raqami", "ota_ona_ism", "telefon", "holat_belgi",
                    "biriktirilgan_sinf", "takror", "yuborilgan"]
    list_display_links = ["raqam", "bola_ism"]
    list_filter = [("holat", TugmachaFiltr), ("sinf_raqami", TugmachaFiltr)]
    show_facets = admin.ShowFacets.ALWAYS
    search_help_text = "Bolaning yoki ota-onaning ismi, yoki telefon raqami."
    search_fields = ["bola_ism", "ota_ona_ism", "telefon"]
    autocomplete_fields = ["biriktirilgan_sinf"]     # 33 ta sinfdan qidirib tanlash
    date_hierarchy = "yuborilgan"

    def get_queryset(self, request):
        # Shu bola (ism + tug'ilgan sana) uchun boshqa ochiq ariza bormi?
        # Saytda ota-onaga buni aytmaymiz: aks holda begona odam ism va sanani
        # yozib, bola arizasi bor-yo'qligini bilib olishi mumkin edi.
        # Shuning uchun takrorni ma'muriyat shu ustunda ko'radi.
        boshqasi = Ariza.objects.filter(
            bola_ism__iexact=OuterRef("bola_ism"),
            tugilgan_sana=OuterRef("tugilgan_sana"),
            holat__in=Ariza.OCHIQ_HOLATLAR,
        ).exclude(pk=OuterRef("pk"))
        return super().get_queryset(request).annotate(_takror=Exists(boshqasi))

    @admin.display(boolean=True, description="Takror?", ordering="_takror")
    def takror(self, obj):
        return obj._takror
    actions = ["korib_chiqilmoqda", "rad_etish"]

    # Ota-ona yozgan ma'lumotni ma'muriyat o'zgartirmaydi, faqat o'qiydi
    readonly_fields = ["raqam", "bola_ism", "tugilgan_sana", "sinf_raqami", "oldingi_maktab",
                       "ota_ona_ism", "telefon", "manzil", "izoh", "rozilik", "yuborilgan"]
    fieldsets = [
        ("Farzand", {"fields": ["raqam", "bola_ism", "tugilgan_sana", "sinf_raqami", "oldingi_maktab"]}),
        ("Ota-ona", {"fields": ["ota_ona_ism", "telefon", "manzil", "izoh", "rozilik", "yuborilgan"]}),
        ("Ma'muriyat qarori", {"fields": ["holat", "biriktirilgan_sinf", "mamuriyat_izohi"]}),
    ]

    @admin.display(description="Ariza №")
    def raqam(self, obj):
        return obj.raqam

    @admin.display(description="Holat", ordering="holat")
    def holat_belgi(self, obj):
        # rangli belgi: yangi — qizil, ko'rilmoqda — sariq, joylashtirildi — yashil, rad — kulrang
        return format_html('<span class="holat holat-{}">{}</span>', obj.holat, obj.get_holat_display())

    @admin.action(description="Tanlanganlarni «Kōrib çiqilmoqda» deb belgilaş")
    def korib_chiqilmoqda(self, request, queryset):
        soni = queryset.filter(holat="yangi").update(holat="korilmoqda")
        self.message_user(request, f"{soni} ta ariza kōrib çiqilmoqda deb belgilandi.")

    @admin.action(description="Tanlanganlarni rad etiş")
    def rad_etish(self, request, queryset):
        soni = queryset.filter(holat__in=Ariza.OCHIQ_HOLATLAR).update(holat="rad")
        self.message_user(request, f"{soni} ta ariza rad etildi.")

    def has_add_permission(self, request):
        # Arizani faqat ota-ona saytdan yuboradi, admin o'zi qo'shmaydi
        return False


# ---------------------------------------------------------------- O'quvchilar

def _formulasiz(qiymat):
    """Excel'ga yozishdan oldin: "=..." kabi matn formula bo'lib ishlab ketmasin.

    Masalan telefon maydoniga "=HYPERLINK(...)" yozilgan bo'lsa, fayl ochilganda
    Excel uni bajarib yuborardi. Oldiga ' qo'yilsa, oddiy matn bo'lib qoladi.
    """
    if isinstance(qiymat, str) and qiymat[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + qiymat
    return qiymat


class SinfRaqamiFilter(admin.SimpleListFilter):
    """O'ng paneldagi filtr: 1, 2 ... 11 (parallel bo'yicha), tugmacha ko'rinishida."""
    title = "parallel (sinf raqami)"
    parameter_name = "parallel"
    template = CHIPLAR

    def lookups(self, request, model_admin):
        return [(str(n), f"{n}-sinf") for n in range(1, 12)]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(sinf__nomi__startswith=f"{self.value()}-")
        return queryset


class SinfgaOtkazishForm(ActionForm):
    """Amallar qatoriga qo'shimcha maydon: "Boshqa sinfga o'tkazish" uchun yangi sinf."""
    yangi_sinf = forms.ModelChoiceField(Sinf.objects.all(), required=False,
                                        label="Yangi sinf", empty_label="— sinf —")


class YuklashForm(forms.Form):
    fayl = forms.FileField(label="Fayl (.xlsx yoki .csv)",
                           help_text="Ustunlar: «F.I.Ş.» (yoki «Familiya» va «Ism»), «Sinf». "
                                     "Ixtiyoriy: «Otasining ismi», «Tuğilgan sana», «Jinsi», "
                                     "«Telefon». Har bir sinf alohida varaqda bōlsa, varaq nomi "
                                     "sinf nomi bōlsin (masalan «5-A»).")
    sinf_yaratish = forms.BooleanField(
        label="Bazada yōq sinflarni avtomatik yaratiş", required=False,
        help_text="Masalan, rōyxatda 5-G sinfi bor-u, saytda yōq bōlsa.")

    def clean_fayl(self):
        fayl = self.cleaned_data["fayl"]
        if fayl.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Fayl 5 MB dan katta bōlmasin.")
        return fayl


@admin.register(Oquvchi)
class OquvchiAdmin(admin.ModelAdmin):
    list_display = ["fish", "sinf_havola", "jinsi", "yoshi", "ota_ona_telefon", "faol"]
    list_display_links = ["fish"]
    list_filter = [SinfRaqamiFilter, ("sinf", SinfFiltri), ("jinsi", TugmachaFiltr), ("faol", TugmachaHaYoq)]
    show_facets = admin.ShowFacets.ALWAYS      # har bir filtr yonida soni: "5-A (32)"
    # "Karimov Aziz" deb yozsa ham topadi: har bir so'z alohida qidiriladi
    search_fields = ["familiya", "ism", "otasining_ismi", "ota_ona_telefon"]
    search_help_text = "Familiya, ism, otasining ismi yoki telefon. Bir neçta sōz yozsa ham bōladi: «Karimov Aziz»."
    list_select_related = ["sinf"]
    list_per_page = 50
    autocomplete_fields = ["sinf"]
    fieldsets = [
        (None, {"fields": [("familiya", "ism", "otasining_ismi"), "sinf", "faol"]}),
        ("Qōşimça", {"fields": ["jinsi", "tugilgan_sana", "ota_ona_telefon"]}),
    ]
    action_form = SinfgaOtkazishForm
    actions = ["sinfga_otkazish", "ketgan_deb_belgilash", "excelga_yuklab_olish"]
    change_list_template = "admin/maktab/oquvchi/change_list.html"

    @admin.display(description="F.I.Ş.", ordering="familiya")
    def fish(self, obj):
        return obj.fish

    # --- sinf tartibi: "05" + "5-A" -> "055-A"; shunda 2-A < 10-A (matn sifatida 10 < 2 bo'lardi)
    def get_queryset(self, request):
        nomi = "sinf__nomi"
        raqam = LPad(Left(nomi, StrIndex(nomi, Value("-")) - 1), 2, Value("0"))
        # super() emas: Django saralashni annotatsiyadan oldin qo'llaydi va "_sinf_tartib"ni topolmaydi
        qs = self.model._default_manager.get_queryset().annotate(_sinf_tartib=Concat(raqam, nomi))
        return qs.order_by(*self.get_ordering(request))

    def get_ordering(self, request):
        return ["_sinf_tartib", "familiya", "ism"]       # odatiy tartib: sinf, keyin familiya

    @admin.display(description="Sinf", ordering="_sinf_tartib")
    def sinf_havola(self, obj):
        # bosilsa shu sinf ro'yxati ochiladi
        manzil = reverse("admin:maktab_oquvchi_changelist") + f"?sinf__id__exact={obj.sinf_id}"
        return format_html('<a class="sinf-belgi" href="{}" title="{} ōquvçilari">{}</a>', manzil, obj.sinf, obj.sinf)

    @admin.display(description="Yoşi", ordering="-tugilgan_sana")
    def yoshi(self, obj):
        if not obj.tugilgan_sana:
            return "—"
        bugun = date.today(); t = obj.tugilgan_sana
        return bugun.year - t.year - ((bugun.month, bugun.day) < (t.month, t.day))

    # --- amallar (ro'yxatda belgilab, pastdagi "Amal" menyusidan tanlanadi)

    # permissions=["change"]: faqat o'zgartirish huquqi bor xodimga ko'rinadi va ishlaydi
    @admin.action(description="Tanlanganlarni boşqa sinfga ōtkaziş", permissions=["change"])
    def sinfga_otkazish(self, request, queryset):
        sinf_id = request.POST.get("yangi_sinf")
        if not sinf_id:
            self.message_user(request, "Amal qatoridagi «Yangi sinf» rōyxatidan sinfni tanlang.",
                              messages.WARNING)
            return
        sinf = Sinf.objects.get(pk=sinf_id)
        soni = queryset.update(sinf=sinf)
        self.message_user(request, f"{soni} nafar ōquvçi {sinf} sinfiga ōtkazildi.")

    @admin.action(description="Tanlanganlarni «maktabdan ketgan» deb belgilaş", permissions=["change"])
    def ketgan_deb_belgilash(self, request, queryset):
        soni = queryset.update(faol=False)
        self.message_user(request, f"{soni} nafar ōquvçi faol emas deb belgilandi.")

    @admin.action(description="Tanlanganlarni Excel faylga yuklab oliş", permissions=["view"])
    def excelga_yuklab_olish(self, request, queryset):
        from openpyxl import Workbook
        kitob = Workbook()
        varaq = kitob.active
        varaq.title = "Ōquvçilar"
        varaq.append(["№", "Familiya", "Ism", "Otasining ismi", "Sinf", "Jinsi",
                      "Tuğilgan sana", "Ota-ona telefoni", "Maktabda ōqiydi"])
        for n, o in enumerate(queryset.select_related("sinf").order_by("sinf__nomi", "familiya", "ism"), 1):
            varaq.append([n] + [_formulasiz(x) for x in [
                o.familiya, o.ism, o.otasining_ismi, o.sinf.nomi, o.get_jinsi_display(),
                o.tugilgan_sana, o.ota_ona_telefon, "ha" if o.faol else "yōq"]])
        for ustun, kenglik in zip("ABCDEFGHI", [5, 18, 14, 18, 7, 11, 14, 17, 10]):
            varaq.column_dimensions[ustun].width = kenglik
        javob = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        javob["Content-Disposition"] = f'attachment; filename="oquvchilar-{date.today()}.xlsx"'
        kitob.save(javob)
        return javob

    # --- Excel'dan yuklash: 1) fayl -> tekshiruv natijasi, 2) tasdiqlash -> bazaga

    # --- tepadagi sodda panel: sinf tugmalari, tartib, holat
    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(request, {**(extra_context or {}), "panel": self._panel(request)})

    def _panel(self, request):
        def url(**ozgar):
            q = request.GET.copy()
            q.pop("p", None)                            # filtr o'zgarsa, 1-sahifaga qaytamiz
            for k, v in ozgar.items():
                if v is None:
                    q.pop(k, None)
                else:
                    q[k] = v
            return "?" + q.urlencode() if q else "?"

        tanlangan_p = request.GET.get("parallel", "")
        tanlangan_s = request.GET.get("sinf__id__exact", "")
        sinf_sonlari = {r["sinf__nomi"]: (r["sinf_id"], r["n"]) for r in
                        Oquvchi.objects.values("sinf_id", "sinf__nomi").annotate(n=Count("id"))}
        parallellar = []
        for n in range(1, 12):
            son = sum(v[1] for k, v in sinf_sonlari.items() if k.startswith(f"{n}-"))
            if son:
                parallellar.append({"nom": n, "son": son, "tanlangan": tanlangan_p == str(n),
                                    "url": url(parallel=str(n), **{"sinf__id__exact": None})})
        sinflar = []
        if tanlangan_p:
            for nom, (pk, son) in sorted(sinf_sonlari.items()):
                if nom.startswith(f"{tanlangan_p}-"):
                    sinflar.append({"nom": nom, "son": son, "tanlangan": tanlangan_s == str(pk),
                                    "url": url(**{"sinf__id__exact": str(pk)})})
        # tartib: "o" parametri — ro'yxat ustunining raqami (0 — belgilash katakchasi)
        ustunlar = ["action_checkbox"] + list(self.get_list_display(request))
        joriy_o = request.GET.get("o", "")
        tartiblar = [
            {"nom": "Sinf bōyiça", "url": url(o=None), "tanlangan": not joriy_o},
            {"nom": "Familiya (A–Z)", "url": url(o=str(ustunlar.index("fish"))), "tanlangan": joriy_o == str(ustunlar.index("fish"))},
            {"nom": "Yoşi bōyiça", "url": url(o=str(ustunlar.index("yoshi"))), "tanlangan": joriy_o == str(ustunlar.index("yoshi"))},
        ]
        faol = request.GET.get("faol__exact", "")
        holatlar = [
            {"nom": "Hammasi", "url": url(**{"faol__exact": None}), "tanlangan": not faol},
            {"nom": "Maktabda ōqiydi", "url": url(**{"faol__exact": "1"}), "tanlangan": faol == "1"},
            {"nom": "Ketganlar", "url": url(**{"faol__exact": "0"}), "tanlangan": faol == "0"},
        ]
        return {"parallellar": parallellar, "sinflar": sinflar, "tartiblar": tartiblar, "holatlar": holatlar,
                "hammasi_url": url(parallel=None, **{"sinf__id__exact": None}),
                "hech_biri": not tanlangan_p and not tanlangan_s, "tanlangan_p": tanlangan_p,
                "tozalash": "?" if request.GET else None}

    def taklif_view(self, request):
        """Qidiruv maydoniga yozilganda pastda chiqadigan takliflar (JSON).

        Har bir so'z familiya, ism yoki otasining ismi boshiga mos kelishi kerak:
        "kar az" -> Karimov Aziz. Bosh qism bo'yicha topilmasa, so'z ichidan ham
        qidiriladi. Yangi alifboda yozilsa ham ("Şa") eski yozuvdagi "Sha" topiladi.
        """
        if not self.has_view_permission(request):
            raise PermissionDenied
        sorov = eski_alifbo(request.GET.get("q", "")).strip()[:60]
        sozlar = [s for s in sorov.split() if s][:4]
        if not sozlar:
            return JsonResponse({"natijalar": []})

        def topish(qidiruv):
            q = Q()
            for soz in sozlar:
                q &= (Q(**{f"familiya__{qidiruv}": soz}) | Q(**{f"ism__{qidiruv}": soz})
                      | Q(**{f"otasining_ismi__{qidiruv}": soz}))
            # eng mosi tepada: familiya boshidan mos -> ism -> otasining ismi
            birinchi = sozlar[0]
            mosligi = Case(When(familiya__istartswith=birinchi, then=Value(0)),
                           When(ism__istartswith=birinchi, then=Value(1)),
                           default=Value(2), output_field=IntegerField())
            return (Oquvchi.objects.filter(q).select_related("sinf")
                    .annotate(_moslik=mosligi).order_by("_moslik", "familiya", "ism"))

        topilgan = list(topish("istartswith")[:8])
        if len(topilgan) < 8:
            bor = {o.pk for o in topilgan}
            topilgan += [o for o in topish("icontains")[:16] if o.pk not in bor][:8 - len(topilgan)]
        return JsonResponse({"natijalar": [
            {"fish": o.fish, "sinf": o.sinf.nomi, "faol": o.faol,
             "url": reverse("admin:maktab_oquvchi_change", args=[o.pk])}
            for o in topilgan
        ]})

    def get_urls(self):
        return [
            path("yuklash/", self.admin_site.admin_view(self.yuklash_view), name="maktab_oquvchi_yuklash"),
            path("taklif/", self.admin_site.admin_view(self.taklif_view), name="maktab_oquvchi_taklif"),
        ] + super().get_urls()

    def yuklash_view(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied
        sessiya_kaliti = "oquvchi_import"
        kontekst = {**self.admin_site.each_context(request), "opts": self.model._meta,
                    "title": "Ōquvçilarni Excel'dan yuklaş"}

        if request.method == "POST" and "tasdiqlash" in request.POST:
            tayyor = request.session.pop(sessiya_kaliti, None)
            if not tayyor:
                self.message_user(request, "Tekşiruv natijasi topilmadi, faylni qaytadan yuklang.",
                                  messages.WARNING)
                return redirect("admin:maktab_oquvchi_yuklash")
            try:
                soni = oquvchi_import.saqlash(tayyor["qatorlar"], tayyor["sinf_yaratish"])
            except ValueError as e:
                self.message_user(request, str(e), messages.ERROR)
                return redirect("admin:maktab_oquvchi_yuklash")
            self.message_user(request, f"{soni} nafar ōquvçi bazaga qōşildi.", messages.SUCCESS)
            return redirect("admin:maktab_oquvchi_changelist")

        form = YuklashForm(request.POST or None, request.FILES or None)
        if (request.method == "POST" and form.is_valid() and form.cleaned_data["sinf_yaratish"]
                and not request.user.has_perm("maktab.add_sinf")):
            form.add_error("sinf_yaratish", "Sinf yaratişga huquqingiz yōq.")
        if request.method == "POST" and form.is_valid():
            fayl = form.cleaned_data["fayl"]
            mavjud = set(Sinf.objects.values_list("nomi", flat=True))
            try:
                tahlil = oquvchi_import.tahlil_qil(fayl, fayl.name, mavjud)
            except Exception as e:  # buzuq fayl: foydalanuvchiga tushunarli xabar
                form.add_error("fayl", f"Faylni ōqib bōlmadi: {e}")
            else:
                sinf_yaratish = form.cleaned_data["sinf_yaratish"]
                request.session[sessiya_kaliti] = {"qatorlar": tahlil.qatorlar, "sinf_yaratish": sinf_yaratish}
                sinflar = {}
                for q in tahlil.qatorlar:
                    sinflar[q["sinf"]] = sinflar.get(q["sinf"], 0) + 1
                kontekst.update({
                    "tahlil": tahlil,
                    "namuna": tahlil.qatorlar[:15],
                    "sinflar": sorted(sinflar.items(), key=lambda x: (int(x[0].split("-")[0]), x[0])),
                    "yangi_sinflar": sorted(tahlil.yangi_sinflar),
                    "sinf_yaratish": sinf_yaratish,
                    "saqlash_mumkin": bool(tahlil.qatorlar) and (sinf_yaratish or not tahlil.yangi_sinflar),
                })
        kontekst["form"] = form
        return render(request, "admin/maktab/oquvchi/yuklash.html", kontekst)
