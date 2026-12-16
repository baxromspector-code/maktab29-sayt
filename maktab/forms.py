import re
from datetime import date

from django import forms

from .models import Ariza, Xabar


def telefon_tekshir(telefon):
    """Ikkala formada ishlatiladi: 9 yoki 12 ta raqam bo'lishi kerak (90 123 45 67 / +998 90 ...)."""
    raqamlar = re.sub(r"\D", "", telefon)  # faqat raqamlarni qoldiramiz
    if len(raqamlar) not in (9, 12):
        raise forms.ValidationError(
            "Telefon raqamini to'liq yozing, masalan: +998 90 123 45 67"
        )
    return telefon.strip()


class XabarForm(forms.ModelForm):
    """ModelForm — maydonlarni modeldan o'zi oladi, qayta yozish shart emas."""

    class Meta:
        model = Xabar
        fields = ["ism", "telefon", "matn"]
        widgets = {
            "ism": forms.TextInput(attrs={"autocomplete": "name"}),
            "telefon": forms.TextInput(attrs={
                "autocomplete": "tel", "inputmode": "tel", "placeholder": "+998 90 123 45 67",
            }),
            "matn": forms.Textarea(attrs={"rows": 5}),
        }

    def clean_telefon(self):
        """clean_<maydon> — shu maydonni tekshiradigan maxsus funksiya."""
        return telefon_tekshir(self.cleaned_data["telefon"])


class ArizaForm(forms.ModelForm):
    """Ota-onaning farzandini sinfga qabul qilish haqidagi arizasi."""

    class Meta:
        model = Ariza
        # holat, biriktirilgan_sinf va ma'muriyat izohini ota-ona ko'rmaydi
        fields = ["bola_ism", "tugilgan_sana", "sinf_raqami", "oldingi_maktab",
                  "ota_ona_ism", "telefon", "manzil", "izoh", "rozilik"]
        widgets = {
            "bola_ism": forms.TextInput(attrs={"placeholder": "Familiya Ism Otasining ismi"}),
            # type="date" — telefonda ham, kompyuterda ham kalendar chiqadi
            "tugilgan_sana": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "ota_ona_ism": forms.TextInput(attrs={"autocomplete": "name"}),
            "telefon": forms.TextInput(attrs={
                "autocomplete": "tel", "inputmode": "tel", "placeholder": "+998 90 123 45 67",
            }),
            "manzil": forms.TextInput(attrs={"autocomplete": "street-address"}),
            "izoh": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sinf ro'yxatining boshida "tanlang" turadi, aks holda "---------" chiqardi
        self.fields["sinf_raqami"].choices = [("", "Sinfni tanlang")] + Ariza.SINF_RAQAMLARI
        # Kalendarda bugundan keyingi kunni tanlab bo'lmaydi
        self.fields["tugilgan_sana"].widget.attrs["max"] = date.today().isoformat()
        # Modelda rozilik majburiy emas (default=False), formada esa belgilash shart
        self.fields["rozilik"].required = True
        self.fields["rozilik"].error_messages["required"] = (
            "Arizani yuborish uchun shaxsiy ma'lumotlarni qayta ishlashga rozilik bering."
        )

    def clean_telefon(self):
        return telefon_tekshir(self.cleaned_data["telefon"])

    def clean_tugilgan_sana(self):
        sana = self.cleaned_data["tugilgan_sana"]
        bugun = date.today()
        if sana > bugun:
            raise forms.ValidationError("Tug'ilgan sana kelajakda bo'lishi mumkin emas.")
        # to'liq yoshi: bu yil tug'ilgan kuni hali kelmagan bo'lsa, bir yil kam
        yosh = bugun.year - sana.year - ((bugun.month, bugun.day) < (sana.month, sana.day))
        if not 5 <= yosh <= 18:
            raise forms.ValidationError(
                f"Farzandingiz {yosh} yoshda chiqyapti. Tug'ilgan sanani tekshiring."
            )
        return sana
