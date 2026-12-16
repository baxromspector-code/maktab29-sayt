from django.apps import AppConfig
from django.conf import settings
from django.db.backends.signals import connection_created


def sxemaga_otish(sender, connection, **kwargs):
    """PostgreSQL'ga har ulanishda jadvallarni alohida sxemada saqlaymiz.

    Supabase'da `public` sxemasi Data API orqali internetga ochiq bo'ladi:
    anon kalit bilan kirgan odam u yerdagi jadvallarni (arizalar, admin parol
    hashlari) o'qishi mumkin edi. API ko'rmaydigan alohida sxema bunga yo'l
    qo'ymaydi va bitta loyihada boshqa ilovalar bilan aralashib ketmaydi.
    """
    sxema = getattr(settings, "DB_SXEMA", "")
    if connection.vendor != "postgresql" or not sxema:
        return
    with connection.cursor() as c:
        c.execute(f'CREATE SCHEMA IF NOT EXISTS "{sxema}"')
        c.execute(f'SET search_path TO "{sxema}"')


class MaktabConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'maktab'

    def ready(self):
        connection_created.connect(sxemaga_otish)
