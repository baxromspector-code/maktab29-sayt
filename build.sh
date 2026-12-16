#!/usr/bin/env bash
# Render har safar yangi kod kelganda shu faylni ishga tushiradi
set -o errexit   # biror qadam xato bersa, deploy to'xtaydi

pip install -r requirements.txt
python manage.py collectstatic --no-input   # CSS/rasmlarni staticfiles/ ga yig'adi
python manage.py migrate --no-input         # bazadagi jadvallarni yangilaydi
python manage.py namuna                     # baza bo'sh bo'lsa: 33 sinf, o'qituvchi, jadval

# Admin foydalanuvchi: Render'da DJANGO_SUPERUSER_USERNAME va
# DJANGO_SUPERUSER_PASSWORD berilgan bo'lsa, bir marta yaratiladi
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --no-input --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.uz}" \
    || echo "Admin allaqachon bor"
fi
