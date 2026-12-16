from django.contrib import messages
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ArizaForm, XabarForm
from .models import Dars, Oqituvchi, Sinf, Yangilik


def bosh_sahifa(request):
    yangiliklar = Yangilik.objects.filter(chop_etilgan=True)[:3]
    return render(request, "maktab/bosh_sahifa.html", {
        "yangiliklar": yangiliklar,
        "oqituvchilar_soni": Oqituvchi.objects.count(),
        "sinflar_soni": Sinf.objects.count(),
    })


def haqida(request):
    return render(request, "maktab/haqida.html")


def yangiliklar(request):
    royxat = Yangilik.objects.filter(chop_etilgan=True)
    sahifa = Paginator(royxat, 6).get_page(request.GET.get("sahifa"))  # har sahifada 6 ta
    return render(request, "maktab/yangiliklar.html", {"sahifa": sahifa})


def yangilik(request, slug):
    # topilmasa 404 sahifa chiqadi, xato emas
    obyekt = get_object_or_404(Yangilik, slug=slug, chop_etilgan=True)
    boshqalar = Yangilik.objects.filter(chop_etilgan=True).exclude(pk=obyekt.pk)[:3]
    return render(request, "maktab/yangilik.html", {"yangilik": obyekt, "boshqalar": boshqalar})


def oqituvchilar(request):
    return render(request, "maktab/oqituvchilar.html", {
        "oqituvchilar": Oqituvchi.objects.all(),
    })


def jadval(request):
    # sinflarni 5-A, 5-B, ..., 10-A, 11-A tartibida saralaymiz (matn bo'yicha emas)
    sinflar = sorted(Sinf.objects.all(), key=lambda s: (s.raqam, s.nomi))
    tanlangan = None
    kunlar = []

    nomi = request.GET.get("sinf")
    if nomi:
        tanlangan = next((s for s in sinflar if s.nomi == nomi), None)
    if tanlangan is None and sinflar:
        tanlangan = sinflar[0]

    if tanlangan:
        # select_related — o'qituvchini bitta so'rovda olib keladi (har dars uchun alohida emas)
        darslar = Dars.objects.filter(sinf=tanlangan).select_related("oqituvchi")
        for raqam, nom in Dars.KUNLAR:
            kunlar.append({
                "nom": nom,
                "darslar": [d for d in darslar if d.kun == raqam],
            })

    # 33 ta sinfni parallel bo'yicha guruhlaymiz: {1: [1-A, 1-B, 1-V], 2: [...], ...}
    parallellar = {}
    for s in sinflar:
        parallellar.setdefault(s.raqam, []).append(s)

    return render(request, "maktab/jadval.html", {
        "sinflar": sinflar,
        "parallellar": parallellar.items(),
        "tanlangan": tanlangan,
        "kunlar": kunlar,
    })


def aloqa(request):
    if request.method == "POST":
        form = XabarForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Xabaringiz yuborildi. Maktab ma'muriyati tez orada bog'lanadi.")
            # POST'dan keyin redirect: sahifa yangilansa forma qayta yuborilmaydi
            return redirect("maktab:aloqa")
    else:
        form = XabarForm()
    return render(request, "maktab/aloqa.html", {"form": form})


def ariza(request):
    if request.method == "POST":
        form = ArizaForm(request.POST)
        if form.is_valid():
            yangi = form.save()
            # Raqamni sessiyada saqlaymiz: manzilda (URL) shaxsiy ma'lumot ko'rinmaydi,
            # sahifa yangilansa ham raqam yo'qolmaydi
            request.session["ariza_raqami"] = yangi.raqam
            return redirect("maktab:ariza_yuborildi")
    else:
        form = ArizaForm()
    return render(request, "maktab/ariza.html", {"form": form})


def ariza_yuborildi(request):
    raqam = request.session.get("ariza_raqami")
    if not raqam:  # to'g'ridan-to'g'ri kirilsa, formaga qaytaramiz
        return redirect("maktab:ariza")
    return render(request, "maktab/ariza_yuborildi.html", {"raqam": raqam})


def salomatlik(request):
    """Ping uchun yengil sahifa: UptimeRobot har 5 daqiqada shu yerga kirib,
    Render'ning bepul serverini uxlatmaydi. Bazaga ham bitta kichik so'rov
    yuboradi, shunda baza ham "jonli" qoladi."""
    Sinf.objects.exists()
    return HttpResponse("ok", content_type="text/plain")
