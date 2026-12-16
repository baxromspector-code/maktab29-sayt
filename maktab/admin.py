from django.contrib import admin
from django.db.models import Exists, OuterRef

from .models import Ariza, Dars, Oqituvchi, Sinf, Xabar, Yangilik

admin.site.site_header = "29-maktab boshqaruv paneli"
admin.site.site_title = "29-maktab"
admin.site.index_title = "Sayt bo'limlari"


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
    list_display = ["nomi", "rahbar"]
    search_fields = ["nomi"]
    inlines = [DarsInline]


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
