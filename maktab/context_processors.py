from django.conf import settings


def maktab(request):
    """Har bir shablonga {{ maktab.nomi }}, {{ maktab.telefon }} va h.k. beradi."""
    return {"maktab": settings.MAKTAB}
