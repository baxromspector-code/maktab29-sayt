from datetime import date

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Exists, OuterRef, Q
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from . import oquvchi_import
from .models import Ariza, Dars, Oqituvchi, Oquvchi, Sinf, Xabar, Yangilik

admin.site.site_header = "29-maktab boshqaruv paneli"
admin.site.site_title = "29-maktab"
admin.site.index_title = "Sayt bo'limlari"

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

    @admin.display(description="O'quvchilar", ordering="_soni")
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
    list_filter = ["oqilgan"]
    readonly_fields = ["ism", "telefon", "matn", "yuborilgan"]  # xabarni o'zgartirib bo'lmaydi


@admin.register(Ariza)
class ArizaAdmin(admin.ModelAdmin):
    list_display = ["raqam", "bola_ism", "sinf_raqami", "ota_ona_ism", "telefon", "holat",
                    "biriktirilgan_sinf", "takror", "yuborilgan"]
    list_display_links = ["raqam", "bola_ism"]
    list_filter = ["holat", "sinf_raqami"]           # o'ng tomonda: holat va sinf bo'yicha saralash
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

    @admin.action(description="Tanlanganlarni «Ko'rib chiqilmoqda» deb belgilash")
    def korib_chiqilmoqda(self, request, queryset):
        soni = queryset.filter(holat="yangi").update(holat="korilmoqda")
        self.message_user(request, f"{soni} ta ariza ko'rib chiqilmoqda deb belgilandi.")

    @admin.action(description="Tanlanganlarni rad etish")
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
    """O'ng paneldagi filtr: 1-sinflar, 2-sinflar ... 11-sinflar (parallel bo'yicha)."""
    title = "sinf raqami (parallel)"
    parameter_name = "parallel"

    def lookups(self, request, model_admin):
        return [(str(n), f"{n}-sinflar") for n in range(1, 12)]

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
                           help_text="Ustunlar: «F.I.Sh.» (yoki «Familiya» va «Ism»), «Sinf». "
                                     "Ixtiyoriy: «Otasining ismi», «Tug'ilgan sana», «Jinsi», "
                                     "«Telefon». Har bir sinf alohida varaqda bo'lsa, varaq nomi "
                                     "sinf nomi bo'lsin (masalan «5-A»).")
    sinf_yaratish = forms.BooleanField(
        label="Bazada yo'q sinflarni avtomatik yaratish", required=False,
        help_text="Masalan, ro'yxatda 5-G sinfi bor-u, saytda yo'q bo'lsa.")

    def clean_fayl(self):
        fayl = self.cleaned_data["fayl"]
        if fayl.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Fayl 5 MB dan katta bo'lmasin.")
        return fayl


@admin.register(Oquvchi)
class OquvchiAdmin(admin.ModelAdmin):
    list_display = ["fish", "sinf", "jinsi", "tugilgan_sana", "ota_ona_telefon", "faol"]
    list_display_links = ["fish"]
    list_filter = [SinfRaqamiFilter, "sinf", "jinsi", "faol"]
    # "Karimov Aziz" deb yozsa ham topadi: har bir so'z alohida qidiriladi
    search_fields = ["familiya", "ism", "otasining_ismi", "ota_ona_telefon"]
    list_select_related = ["sinf"]
    list_per_page = 50
    autocomplete_fields = ["sinf"]
    fieldsets = [
        (None, {"fields": [("familiya", "ism", "otasining_ismi"), "sinf", "faol"]}),
        ("Qo'shimcha", {"fields": ["jinsi", "tugilgan_sana", "ota_ona_telefon"]}),
    ]
    action_form = SinfgaOtkazishForm
    actions = ["sinfga_otkazish", "ketgan_deb_belgilash", "excelga_yuklab_olish"]
    change_list_template = "admin/maktab/oquvchi/change_list.html"

    @admin.display(description="F.I.Sh.", ordering="familiya")
    def fish(self, obj):
        return obj.fish

    # --- amallar (ro'yxatda belgilab, pastdagi "Amal" menyusidan tanlanadi)

    # permissions=["change"]: faqat o'zgartirish huquqi bor xodimga ko'rinadi va ishlaydi
    @admin.action(description="Tanlanganlarni boshqa sinfga o'tkazish", permissions=["change"])
    def sinfga_otkazish(self, request, queryset):
        sinf_id = request.POST.get("yangi_sinf")
        if not sinf_id:
            self.message_user(request, "Amal qatoridagi «Yangi sinf» ro'yxatidan sinfni tanlang.",
                              messages.WARNING)
            return
        sinf = Sinf.objects.get(pk=sinf_id)
        soni = queryset.update(sinf=sinf)
        self.message_user(request, f"{soni} nafar o'quvchi {sinf} sinfiga o'tkazildi.")

    @admin.action(description="Tanlanganlarni «maktabdan ketgan» deb belgilash", permissions=["change"])
    def ketgan_deb_belgilash(self, request, queryset):
        soni = queryset.update(faol=False)
        self.message_user(request, f"{soni} nafar o'quvchi faol emas deb belgilandi.")

    @admin.action(description="Tanlanganlarni Excel faylga yuklab olish", permissions=["view"])
    def excelga_yuklab_olish(self, request, queryset):
        from openpyxl import Workbook
        kitob = Workbook()
        varaq = kitob.active
        varaq.title = "O'quvchilar"
        varaq.append(["№", "Familiya", "Ism", "Otasining ismi", "Sinf", "Jinsi",
                      "Tug'ilgan sana", "Ota-ona telefoni", "Maktabda o'qiydi"])
        for n, o in enumerate(queryset.select_related("sinf").order_by("sinf__nomi", "familiya", "ism"), 1):
            varaq.append([n] + [_formulasiz(x) for x in [
                o.familiya, o.ism, o.otasining_ismi, o.sinf.nomi, o.get_jinsi_display(),
                o.tugilgan_sana, o.ota_ona_telefon, "ha" if o.faol else "yo'q"]])
        for ustun, kenglik in zip("ABCDEFGHI", [5, 18, 14, 18, 7, 11, 14, 17, 10]):
            varaq.column_dimensions[ustun].width = kenglik
        javob = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        javob["Content-Disposition"] = f'attachment; filename="oquvchilar-{date.today()}.xlsx"'
        kitob.save(javob)
        return javob

    # --- Excel'dan yuklash: 1) fayl -> tekshiruv natijasi, 2) tasdiqlash -> bazaga

    def get_urls(self):
        return [
            path("yuklash/", self.admin_site.admin_view(self.yuklash_view), name="maktab_oquvchi_yuklash"),
        ] + super().get_urls()

    def yuklash_view(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied
        sessiya_kaliti = "oquvchi_import"
        kontekst = {**self.admin_site.each_context(request), "opts": self.model._meta,
                    "title": "O'quvchilarni Excel'dan yuklash"}

        if request.method == "POST" and "tasdiqlash" in request.POST:
            tayyor = request.session.pop(sessiya_kaliti, None)
            if not tayyor:
                self.message_user(request, "Tekshiruv natijasi topilmadi, faylni qaytadan yuklang.",
                                  messages.WARNING)
                return redirect("admin:maktab_oquvchi_yuklash")
            try:
                soni = oquvchi_import.saqlash(tayyor["qatorlar"], tayyor["sinf_yaratish"])
            except ValueError as e:
                self.message_user(request, str(e), messages.ERROR)
                return redirect("admin:maktab_oquvchi_yuklash")
            self.message_user(request, f"{soni} nafar o'quvchi bazaga qo'shildi.", messages.SUCCESS)
            return redirect("admin:maktab_oquvchi_changelist")

        form = YuklashForm(request.POST or None, request.FILES or None)
        if (request.method == "POST" and form.is_valid() and form.cleaned_data["sinf_yaratish"]
                and not request.user.has_perm("maktab.add_sinf")):
            form.add_error("sinf_yaratish", "Sinf yaratishga huquqingiz yo'q.")
        if request.method == "POST" and form.is_valid():
            fayl = form.cleaned_data["fayl"]
            mavjud = set(Sinf.objects.values_list("nomi", flat=True))
            try:
                tahlil = oquvchi_import.tahlil_qil(fayl, fayl.name, mavjud)
            except Exception as e:  # buzuq fayl: foydalanuvchiga tushunarli xabar
                form.add_error("fayl", f"Faylni o'qib bo'lmadi: {e}")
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
