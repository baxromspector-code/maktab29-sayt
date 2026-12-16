# 29-maktab sayti — reja

Texnologiya: Python 3.12, Django 5.2, SQLite, oddiy HTML/CSS (tashqi freymvorksiz).

## Sahifalar
1. **Bosh sahifa** — maktab haqida qisqa ma'lumot, raqamlar (o'quvchilar, o'qituvchilar, sinflar), so'nggi 3 ta yangilik.
2. **Maktab haqida** — tarix, maqsad, manzil.
3. **Yangiliklar** — ro'yxat (sahifalab) va har bir yangilikning alohida sahifasi.
4. **O'qituvchilar** — ism, fan, toifa, rasm.
5. **Dars jadvali** — sinf tanlanadi, hafta kunlari bo'yicha darslar ko'rinadi.
6. **Aloqa** — manzil, telefon va xabar yuborish formasi (xabar bazaga yoziladi).
7. **Admin panel** — `/admin/` orqali hammasini boshqarish.

## Qadamlar
1. Virtual muhit, Django o'rnatish, loyiha (`config`) va ilova (`maktab`) yaratish.
2. Sozlamalar: o'zbek tili, Toshkent vaqti, static/media papkalar.
3. Modellar: `Yangilik`, `Oqituvchi`, `Sinf`, `Dars`, `Xabar`.
4. Admin panelga modellarni ulash.
5. View va URL'lar.
6. Shablonlar: `base.html` + har bir sahifa, moslashuvchan (telefon uchun ham) dizayn.
7. Aloqa formasi (ModelForm) va xabar yuborilgandan keyin bildirishnoma.
8. Namuna ma'lumotlar uchun buyruq: `python manage.py namuna`.
9. Testlar: har bir sahifa ochilishi va forma ishlashi.
10. Ishga tushirish va brauzerda tekshirish.
