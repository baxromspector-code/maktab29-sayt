from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("maktab.urls")),  # qolgan barcha manzillar maktab ilovasida
]

# Ishlab chiqish paytida (DEBUG=True) yuklangan rasmlarni Django o'zi ko'rsatadi
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
