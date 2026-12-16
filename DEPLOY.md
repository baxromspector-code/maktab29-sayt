# 29-maktab saytini Render'ga chiqarish

Baza: Supabase'dagi **maktab-direktor-bot** loyihasi, alohida `sayt29` sxemasi.
Bot jadvallari `maktab` sxemasida qoladi, ular bir-biriga aralashmaydi.

## 1. Supabase: baza manzilini olish
1. supabase.com → **maktab-direktor-bot** loyihasi → yuqoridagi **Connect** tugmasi.
2. **Session pooler** bo'limidagi manzilni nusxalang. U taxminan shunday ko'rinadi:
   `postgresql://postgres.<loyiha-id>:[YOUR-PASSWORD]@aws-…-eu-central-1.pooler.supabase.com:5432/postgres`
3. `[YOUR-PASSWORD]` o'rniga baza parolini qo'ying. Parolni bilmasangiz: **Database → Settings → Reset database password**.
   Diqqat: parolni almashtirsangiz, bot ham yangi parol bilan ulanishi kerak bo'ladi.

> "Direct connection" (`db.….supabase.co`) emas, aynan **Session pooler**ni oling: Render IPv6'ni qo'llamaydi.
> "Transaction pooler" (6543-port) ham to'g'ri kelmaydi: unda sxema sozlamasi saqlanmaydi.

## 2. Render: saytni yaratish
1. render.com → GitHub bilan kiring.
2. **New → Blueprint** → `maktab29-sayt` reposini tanlang. Render `render.yaml` ni o'zi o'qiydi.
3. So'ralgan qiymatlarni kiriting:
   - `DATABASE_URL`: 1-qadamdagi manzil
   - `DJANGO_SUPERUSER_USERNAME`: admin login (masalan `direktor`)
   - `DJANGO_SUPERUSER_PASSWORD`: admin paroli
4. **Apply** bosing. 3–5 daqiqadan keyin sayt `https://maktab29.onrender.com` (yoki shunga o'xshash) manzilda ochiladi.
   Admin panel: `/admin/`.

## 3. Uxlatmaslik (bepul tarifda)
1. uptimerobot.com → bepul akkaunt → **New monitor**.
2. Turi: **HTTP(s)**, manzil: `https://<sayt>.onrender.com/salomatlik/`, interval: **5 minutes**.

Shunda server uxlamaydi, Supabase bazasi ham faol qoladi.
Pullik yo'l: `render.yaml` da `plan: starter` (~$7/oy) qo'ysangiz, ping kerak bo'lmaydi.

## Bilib qo'ying
- Yangi kodni `git push` qilgach, Render panelida **Manual Deploy → Deploy latest commit** bosiladi.
- Admin orqali yuklangan rasmlar bepul serverda qayta ishga tushganda o'chadi. Matnlar va arizalar bazada, ular saqlanib qoladi.
