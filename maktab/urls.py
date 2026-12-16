from django.urls import path

from . import views

app_name = "maktab"  # shablonda {% url 'maktab:aloqa' %} deb yozish uchun

urlpatterns = [
    path("", views.bosh_sahifa, name="bosh"),
    path("haqida/", views.haqida, name="haqida"),
    path("yangiliklar/", views.yangiliklar, name="yangiliklar"),
    path("yangiliklar/<slug:slug>/", views.yangilik, name="yangilik"),
    path("oqituvchilar/", views.oqituvchilar, name="oqituvchilar"),
    path("dars-jadvali/", views.jadval, name="jadval"),
    path("aloqa/", views.aloqa, name="aloqa"),
    path("ariza/", views.ariza, name="ariza"),
    path("ariza/yuborildi/", views.ariza_yuborildi, name="ariza_yuborildi"),
    path("salomatlik/", views.salomatlik, name="salomatlik"),  # uxlatmaslik uchun ping
]
