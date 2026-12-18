from urllib.parse import quote

from django.conf import settings
from django.utils.functional import SimpleLazyObject


def _oquvchilar_soni():
    """Bazadagi faol o'quvchilar soni. Baza hali bo'sh bo'lsa, settings'dagi son."""
    from .models import Oquvchi
    return Oquvchi.objects.filter(faol=True).count() or settings.MAKTAB["oquvchilar_soni"]


def _xarita(m):
    """Xarita havolalari: saytga joylanadigan OpenStreetMap va tashqi ilovalar."""
    nuqta = m.get("xarita")
    if not nuqta:
        return None
    lat, lon = nuqta["lat"], nuqta["lon"]
    d_lat, d_lon = 0.006, 0.010                      # ~1,3 km x 1,7 km atrofi
    nom = quote(m["qisqa"])
    return {
        "lat": lat, "lon": lon,
        "osm_embed": ("https://www.openstreetmap.org/export/embed.html"
                      f"?bbox={lon - d_lon}%2C{lat - d_lat}%2C{lon + d_lon}%2C{lat + d_lat}"
                      f"&layer=mapnik&marker={lat}%2C{lon}"),
        "osm": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}",
        "yandex": f"https://yandex.uz/maps/?pt={lon},{lat}&z=17&l=map",
        "google": f"https://www.google.com/maps/search/?api=1&query={lat},{lon}",
        # Android: telefondagi xarita ilovasini (Yandex, Google, 2GIS...) ochadi
        "geo": f"geo:{lat},{lon}?q={lat},{lon}({nom})",
    }


def maktab(request):
    """Har bir shablonga {{ maktab.nomi }}, {{ maktab.telefon }} va h.k. beradi.

    oquvchilar_soni "dangasa" (SimpleLazyObject): bazaga so'rov faqat shablon
    shu sonni haqiqatan chiqarganda yuboriladi, boshqa sahifalarda yuborilmaydi.
    """
    m = settings.MAKTAB
    return {"maktab": {**m,
                       "oquvchilar_soni": SimpleLazyObject(_oquvchilar_soni),
                       "xarita_havolalar": _xarita(m)}}
