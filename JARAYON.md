# 29-maktab sayti: qurilish jarayoni

Bu faylda saytni qurishdagi har bir qadam va uning sababi qisqa yozilgan.

## 1-qadam. Virtual muhit va Django o'rnatish

```powershell
python -m venv C:\Users\1\.venvs\maktab29
C:\Users\1\.venvs\maktab29\Scripts\python -m pip install django pillow
```

- **Virtual muhit (venv)** — har bir loyihaning kutubxonalari alohida turadi, boshqa loyihalarga xalaqit bermaydi.
- venv qisqa yo'lga qo'yildi: loyiha papkasining yo'li juda uzun bo'lgani uchun Windows fayllarni yoza olmadi (260 belgi cheklovi).
- **Pillow** — rasm maydonlari (`ImageField`) uchun kerak.
- `requirements.txt` — qaysi kutubxonalar kerakligini yozib qo'yadi. Boshqa kompyuterda `pip install -r requirements.txt` bilan hammasi o'rnatiladi.

## 2-qadam. Loyiha va ilova yaratish

```powershell
python -m django startproject config .
python manage.py startapp maktab
```

- `config` — loyiha sozlamalari (settings, asosiy urls).
- `maktab` — saytning o'zi: modellar, sahifalar, shablonlar. Django'da bitta loyiha ichida bir nechta "ilova" (app) bo'lishi mumkin.
- `manage.py` — barcha buyruqlarni ishga tushiradigan fayl (server, migratsiya va h.k.).

## 3-qadam. Sozlamalar (`config/settings.py`)

- `INSTALLED_APPS` ga `'maktab'` qo'shildi, aks holda Django ilovamizni ko'rmaydi.
- `LANGUAGE_CODE = 'uz'` va `TIME_ZONE = 'Asia/Tashkent'`: admin panel o'zbekcha, vaqt Toshkent bo'yicha.
- `MEDIA_URL` / `MEDIA_ROOT`: admin orqali yuklangan rasmlar `media/` papkasiga tushadi.

## 4-qadam. Modellar (`maktab/models.py`)

Model bazadagi jadval, maydon esa uning ustuni.

| Model | Nima saqlaydi |
|---|---|
| `Yangilik` | sarlavha, slug (manzildagi nom), matn, rasm, sana |
| `Oqituvchi` | ism, fan, toifa (tanlov ro'yxati), tajriba |
| `Sinf` | sinf nomi va sinf rahbari (`ForeignKey`, ya'ni boshqa jadvalga bog'lanish) |
| `Dars` | qaysi sinf, qaysi kun, nechanchi soat, qaysi fan |
| `Xabar` | aloqa formasidan kelgan xabar |

Foydali tushunchalar:
- `verbose_name`: admin panelda ko'rinadigan o'zbekcha nom.
- `ordering = ["-sana"]`: minus belgisi "teskari tartib" degani, ya'ni eng yangisi birinchi.
- `UniqueConstraint`: bir sinfda bir vaqtda ikkita dars bo'lib qolishiga yo'l qo'ymaydi.
- `on_delete=SET_NULL`: o'qituvchi o'chirilsa, dars o'chmaydi, faqat o'qituvchi maydoni bo'sh qoladi.

## 5-qadam. Admin panel (`maktab/admin.py`)

- `@admin.register(...)` modelni `/admin/` ga chiqaradi.
- `list_display`: ro'yxatda qaysi ustunlar ko'rinishi.
- `prepopulated_fields`: sarlavha yozilganda slug avtomatik to'ladi.
- `TabularInline`: sinfni ochganda uning darslari jadval ko'rinishida chiqadi va o'sha joyning o'zida tahrirlanadi.

## 6-qadam. Migratsiya

```powershell
python manage.py makemigrations   # modellardan "reja" (migratsiya fayli) tuzadi
python manage.py migrate          # rejani bazaga qo'llaydi, jadvallar yaratiladi
```

Modelga yangi maydon qo'shsangiz, shu ikki buyruqni yana ishga tushirasiz.

> VS Code'dagi qizil chiziqlar haqida: VS Code loyihaning virtual muhitini bilmasa, Django maydonlarini xato deb ko'rsatadi. `.vscode/settings.json` da interpreter ko'rsatildi. Pastki o'ng burchakda Python versiyasini bosib, `maktab29` ni tanlasangiz chiziqlar yo'qoladi.

## 7-qadam. Forma, view va URL'lar

- **`maktab/forms.py`**: `XabarForm` bu `ModelForm`, maydonlarini `Xabar` modelidan o'zi oladi. `clean_telefon` telefon raqamini tekshiradi: 9 yoki 12 ta raqam bo'lmasa, o'zbekcha xato chiqaradi.
- **`maktab/views.py`**: har bir sahifa uchun bitta funksiya. Funksiya bazadan ma'lumot oladi va `render(...)` bilan shablonga beradi.
  - `Paginator`: yangiliklarni 6 tadan sahifalarga bo'ladi.
  - `get_object_or_404`: yangilik topilmasa, xato o'rniga 404 sahifa chiqadi.
  - `select_related("oqituvchi")`: jadvaldagi har bir dars uchun alohida so'rov yubormaydi, hammasini bitta so'rovda oladi (tezlik uchun).
  - Aloqa formasi yuborilgach `redirect` qilinadi. Shunda sahifa yangilansa, forma ikkinchi marta yuborilmaydi.
- **`maktab/urls.py`**: manzil va funksiyani bog'laydi (`/aloqa/` → `views.aloqa`). `name="aloqa"` berilgani uchun shablonda manzilni qo'lda yozmaymiz, `{% url 'maktab:aloqa' %}` deymiz.
- **`config/urls.py`**: asosiy fayl. `/admin/` va qolgan hamma manzilni `maktab.urls` ga yo'naltiradi.

## 8-qadam. Maktab ma'lumotlari bir joyda

`config/settings.py` oxirida `MAKTAB = {...}` bor: nomi, manzil, telefon, pochta. `maktab/context_processors.py` uni har bir shablonga `{{ maktab.telefon }}` ko'rinishida beradi. Telefon raqami o'zgarsa, faqat shu yerni tahrirlaysiz.

> `TODO` deb belgilangan qatorlarga maktabning haqiqiy ma'lumotlarini yozing.

## 9-qadam. Dizayn (shablonlar va CSS)

G'oya: **o'zbek maktab daftari**.
- Fon katakli qog'oz, chap tomonda qizil hoshiya chizig'i bor.
- Sarlavhalar ko'k siyoh rangida, faol menyu bandi o'qituvchining qizil ruchkasidek to'lqinli chiziq bilan belgilanadi.
- Bosh sahifadagi katta "29" qo'lyozma shriftda (Caveat), siyoh bilan yozilayotgandek ochiladi. Saytdagi yagona animatsiya shu.
- Yangiliklar sanasi daftardagidek qizil hoshiyaga yoziladi.
- O'qituvchilar ro'yxati sinf jurnali ko'rinishida, dars jadvali esa kundalikning ikki beti ko'rinishida.
- Pastki qism sinf doskasidek yashil rangda.

Fayllar:
- `templates/maktab/base.html`: umumiy ramka (menyu, pastki qism). Boshqa sahifalar `{% extends "maktab/base.html" %}` bilan undan meros oladi va faqat `{% block content %}` ni to'ldiradi.
- `_yozuvlar.html`: yangiliklar ro'yxati bo'lagi. U ham bosh sahifada, ham yangiliklar sahifasida `{% include %}` bilan ishlatiladi. Bitta kod ikki joyda.
- `static/maktab/style.css`: barcha ranglar `:root` da o'zgaruvchi qilib berilgan (`--siyoh`, `--hoshiya`...). Rangni o'zgartirish uchun faqat shu qatorlarni tahrirlaysiz.
- Telefon uchun `@media (max-width: 900px)` bo'limi bor: menyu "Menyu" tugmasiga yig'iladi, ustunlar bitta qatorga tushadi.
- Animatsiyani yoqtirmaydigan foydalanuvchilar uchun `prefers-reduced-motion` hisobga olingan.

Brauzerda tekshirganda topilgan va tuzatilgan 2 ta kamchilik:
1. Qo'lyozma "9" harfi qutisidan chiqib, animatsiya uni kesib qo'ygan edi. `padding-right` qo'shib tuzatildi.
2. Qizil chiziq bo'limlar orasida uzilib qolgan edi. Bo'shliqlar `.varaq` ichiga ko'chirildi.

## 10-qadam. Namuna ma'lumotlar

```powershell
python manage.py namuna              # bazani to'ldiradi
python manage.py namuna --tozalash   # eskisini o'chirib, qaytadan to'ldiradi
```

Bu Django'dagi o'z buyrug'imiz: `maktab/management/commands/namuna.py`. 12 ta o'qituvchi, 8 ta sinf, 270 ta dars va 7 ta yangilik yaratadi. Ismlar o'ylab topilgan, haqiqiy ma'lumotlarni admin panel orqali kiriting.
`@transaction.atomic` degani: o'rtada xato chiqsa, hech narsa yozilmaydi (yo hammasi yoziladi, yo hech narsa).

## 11-qadam. Testlar

```powershell
python manage.py test maktab
```

9 ta test bor: hamma sahifa ochiladimi, yashirin yangilik 404 beradimi, sinflar to'g'ri tartibdami (5-A ... 11-A), forma to'g'ri xabarni saqlab, noto'g'ri telefonni qaytaradimi. Natija: **9 ta testdan 9 tasi o'tdi**.

Test birinchi marta yiqilgan edi: Django `'` belgisini HTMLda `&#x27;` qilib yozadi (xavfsizlik uchun), test esa oddiy matnni qidirgan. Testda `escape()` ishlatib tuzatildi. Bu saytdagi xato emas edi.

## 12-qadam. Ishga tushirish

```powershell
C:\Users\1\.venvs\maktab29\Scripts\activate
python manage.py runserver 8029
```

Brauzerda: http://localhost:8029

Admin panelga kirish uchun avval o'zingizga hisob yarating (login va parolni o'zingiz kiritasiz):

```powershell
python manage.py createsuperuser
```

Keyin http://localhost:8029/admin/ ga kiring. U yerda yangilik, o'qituvchi, sinf va darslarni qo'shishingiz, kelgan xabarlarni o'qishingiz mumkin.

> CSS'ni o'zgartirganingizdan keyin brauzerda eski ko'rinish qolsa, **Ctrl+F5** bosing: brauzer eski faylni xotirasidan ko'rsatgan bo'ladi.

## Loyiha tuzilishi

```
config/            sozlamalar va asosiy urls
maktab/
  models.py        jadvallar
  admin.py         admin panel
  forms.py         aloqa formasi
  views.py         sahifalar mantig'i
  urls.py          manzillar
  context_processors.py
  management/commands/namuna.py
  templates/maktab/  HTML shablonlar
  static/maktab/style.css
  tests.py
REJA.md            reja
JARAYON.md         shu fayl
```

## 13-qadam. 33 ta sinfga moslash

Maktabda 33 ta sinf bor: 1-sinfdan 11-sinfgacha, har birida **A, B, V** (11 × 3 = 33).

**Namuna buyrug'i (`namuna.py`) qayta yozildi:**
- Sinflar ro'yxati qo'lda yozilmaydi, bitta qatorda yasaladi:
  ```python
  SINFLAR = [f"{raqam}-{harf}" for raqam in range(1, 12) for harf in ["A", "B", "V"]]
  ```
- O'qituvchilar soni 37 ta: 12 ta boshlang'ich sinf o'qituvchisi (1–4-sinflarning har biriga bittadan) va 25 ta fan o'qituvchisi.
- 1–4-sinflarda darslarning ko'pini o'z sinf o'qituvchisi o'tadi. Ingliz tili va jismoniy tarbiyani esa mutaxassis o'tadi.
- Kuniga darslar soni: 1–4-sinfda 4 ta, 5–6-sinfda 5 ta, 7–11-sinfda 6 ta. Jami 1008 ta dars.
- **To'qnashuvsiz jadval.** Har bir kun va soat uchun "shu soatda kim band" ro'yxati (`band = set()`) yuritiladi. Sinfga faqat bo'sh o'qituvchisi bor fan tanlanadi, shuning uchun bitta o'qituvchi bir vaqtda ikki sinfga tushmaydi. Bu usul "ochko'z algoritm" (greedy) deyiladi: har qadamda hozirgi eng mos variant olinadi.
- `bulk_create`: 1008 ta darsni bittalab emas, bitta so'rov bilan yozadi. Bu ancha tez.
- Bazada sinflar allaqachon bo'lsa, buyruq hech narsa qilmaydi va `--tozalash` ni eslatadi. Shunda admin orqali kiritilgan ma'lumot tasodifan aralashib ketmaydi.

**Dars jadvali sahifasi:**
- 33 ta tugma bitta qatorda chalkash ko'rinardi. Endi ular parallel bo'yicha guruhlangan: "5-sinf: A B V". Buning uchun view'da `parallellar` lug'ati tuziladi: `{1: [1-A, 1-B, 1-V], 2: [...], ...}`.
- Telefonda 11 qator tugma butun ekranni egallab, jadvalni pastga surib yuborardi. Shuning uchun telefonda tugmalar o'rniga ochiladigan ro'yxat (`<select>`) chiqadi. Sinf tanlanishi bilan `onchange="this.form.submit()"` sahifani o'zi yangilaydi.

**Yangi testlar (jami 12 ta, hammasi o'tdi):**
- `test_33_ta_sinf`: bazada aynan 33 ta sinf bor.
- `test_oqituvchi_bir_vaqtda_ikki_sinfda_emas`: hech bir o'qituvchi bir vaqtda ikki sinfga tushmagan.
- `test_kichik_sinflarda_darslar_kam`: 1-sinfda kuniga 4 ta, 11-sinfda 6 ta dars.

```powershell
python manage.py namuna --tozalash   # eski namunani o'chirib, 33 sinf bilan qayta to'ldiradi
```

> Sinf harflari boshqacha bo'lsa (masalan A, B, D yoki A, B, V, G), `namuna.py` dagi `HARFLAR` ro'yxatini o'zgartiring. Haqiqiy sinflarni admin paneldagi "Sinflar" bo'limidan ham qo'shish mumkin.

## 14-qadam. O'quvchilar soni

Maktabda 1033 ta o'quvchi bor. `config/settings.py` dagi `MAKTAB` ichida bitta qator o'zgardi:

```python
"oquvchilar_soni": 1033,
```

Bu son bosh sahifada ham, "Maktab haqida" sahifasida ham ko'rinadi. Ikkalasi ham `{{ maktab.oquvchilar_soni }}` dan o'qiydi, shuning uchun faqat bitta joyni o'zgartirish yetarli bo'ldi. 8-qadamda ma'lumotlarni bir joyga yig'ishning foydasi shu.

## 15-qadam. Skeuomorfizm elementlari

Telegram'dagi "Skeuomorphism Dashboard V2" videosidan ilhomlanib, saytga maktabda haqiqatan bor narsalarning ko'rinishi qo'shildi. Skeuomorfizm deganda ekrandagi elementni haqiqiy buyumga (qog'oz, charm, papka) o'xshatib chizish tushuniladi.

Videodagi dizayn ofis uchun qilingan CRM paneli edi, shuning uchun 1:1 ko'chirilmadi. Faqat maktabda bor narsalar olindi, asos esa o'sha "katak daftar" bo'lib qoldi.

Barcha yangi ranglar `:root` da: `--probka`, `--charm`, `--tikuv`, `--manila`.

**1. Yangiliklar: e'lonlar taxtasi** (`_yozuvlar.html`, `.taxta`, `.elon`)
- Probka teksturasi rasm emas: ikkita `radial-gradient` qatlamidan yasalgan mayda dog'lar. Shuning uchun sahifa og'irlashmaydi.
- Har bir yangilik knopka (`::before`) bilan qadalgan qog'oz. `:nth-child(3n + 2)` va `:nth-child(3n)` yordamida qog'ozlar oq, sariq va ko'k bo'lib navbatlashadi, har biri boshqacha qiyshaygan.
- `a::after { position: absolute; inset: 0 }` texnikasi: sarlavhadagi havola butun qog'ozni qoplaydi, shuning uchun qog'ozning istalgan joyini bosish mumkin.
- Sichqoncha olib borilganda qog'oz to'g'rilanib ko'tariladi. Bu harakat foydalanuvchining amaliga javob beradi, o'z-o'zidan qimirlamaydi.

**2. Dars jadvali: charm muqovali kundalik** (`.kundalik-muqova`)
- Jigarrang charm fon va `outline: dashed` + manfiy `outline-offset` bilan chizilgan tikuv ipi.
- Ikki bet orasidagi ko'k chiziq o'rniga kitob buklanishidagidek yumshoq gradient soya.

**3. O'qituvchilar: quloqchali jurnal papkalari** (`.jurnal`, `.quloqcha`)
- Har bir o'qituvchi manila papka ko'rinishidagi kartochkada. Fan nomi papka quloqchasida turadi (`position: absolute; bottom: 100%`).
- Manila ustida kulrang matn yomon o'qilardi, shuning uchun `--manila-matn` (to'q jigarrang) ishlatildi.

**Xato va uni tuzatish:** jadval shablonini skript bilan o'zgartirganda, skript tashqi `{% else %}` o'rniga ichkaridagi ("Dars yo'q") `{% else %}` ni topib oldi va teglar aralashib ketdi. Xato ko'rib chiqilib, qo'lda tuzatildi.
Saboq: shablonni matn qidiruvi bilan o'zgartirganda, bir xil teg bir necha marta uchrashi mumkinligini hisobga olish kerak.

12 ta testning hammasi o'tdi. Brauzerda kompyuter va tor ekran ko'rinishi tekshirildi: gorizontal siljish yo'q, 37 ta quloqchaning birortasida ham fan nomi kesilmagan.

## 16-qadam. Katakli dizayn olib tashlandi: to'liq skeuomorfizm

Katakli daftar uslubi (katak fon, qizil hoshiya chizig'i, qo'lyozma "29") butunlay olib tashlandi. Butun sayt skeuomorfizm uslubiga o'tdi: har bir element maktabdagi haqiqiy buyumga o'xshatildi. `style.css` noldan qayta yozildi.

| Joy | Avval | Endi |
|---|---|---|
| Fon | katakli qog'oz, qizil hoshiya | iliq qog'oz rangi, mayda tola teksturasi |
| Menyu | oq chiziq | charm tasma, pastida tikuv ipi, tanlangan band bo'rtib turgan krem tugma |
| Logotip | qo'lyozma "29" | latun (oltinrang) nishon ichida "29" |
| Bosh sahifa | katta qo'lyozma "29" | yog'och ramkali yashil sinf doskasi, bo'r bilan yozilgan "29", sana va shior, tokchada bo'r |
| Sarlavhalar | Onest | PT Serif (darslik shriftiga o'xshaydi) |
| Tugmalar | tekis | bosiladigan: asosiysi charm, ikkinchisi qog'oz. Bosilganda 2px pastga tushadi (`:active`) |
| Maktab tarixi | hoshiyadagi yil | ko'k siyohli muhr (pechat): `border: 4px double` va biroz burilgan |
| Forma | ko'k ramka | qog'oz varaq, maydonlar qog'ozga botib kirgandek (`inset` soya) |
| Pastki qism | yashil doska | charm, tepasida tikuv ipi |

E'lonlar taxtasi, charm kundalik va manila papkalar saqlandi, ular yangi uslubga allaqachon mos edi.

**Doskadagi sana har kuni o'zi yangilanadi:**

```django
{% now "j-F, l" as bugun %}
<p class="doska-sana">{{ bugun|lower }}</p>
```

`{% now %}` server vaqtini oladi: `j` kun, `F` oy nomi, `l` hafta kuni. `LANGUAGE_CODE = 'uz'` bo'lgani uchun natija o'zbekcha chiqadi: "16-dekabr, chorshanba". O'qituvchilar har kuni doskaga sanani yozadi, sayt ham shunday qiladi.

**Charm qayta ishlatiladi:** menyu ham, pastki qism ham bitta `.charm` klassidan foydalanadi (rang, donadorlik). Ularning farqi faqat tikuv ipi qaysi chetda turishida.

**Tekshiruv:** 12 ta test o'tdi. Brauzerda kompyuter (1280px) va telefon (375px) ko'rinishida tekshirildi: sahifa yon tomonga siljimaydi, telefon menyusi ochilib-yopiladi, PT Serif shrifti yuklanadi.

## 17-qadam. Ota-onalar uchun ariza topshirish

Ota-ona saytdan farzandini maktabga (kerakli sinfga) yozdirish uchun ariza yuboradi. Ma'muriyat arizani admin panelda ko'rib chiqadi va bolani aniq sinfga (masalan, 1-B) joylashtiradi.

**Yo'l:** `/ariza/` (forma) → `/ariza/yuborildi/` (muhr va ariza raqami).

### Model: `Ariza` (`maktab/models.py`)
- Farzand haqida: F.I.Sh., tug'ilgan sana, qaysi sinfga (1–11), hozirgi maktabi.
- Ota-ona haqida: F.I.Sh., telefon, manzil, izoh, **rozilik** (shaxsiy ma'lumotlarni qayta ishlashga).
- Ma'muriyat to'ldiradi: `holat` (yangi, ko'rib chiqilmoqda, sinfga joylashtirildi, rad etildi), `biriktirilgan_sinf`, ma'muriyat izohi.
- `raqam`: ota-onaga ko'rsatiladigan raqam, masalan `2026-0001`.
- `clean()`: holat "sinfga joylashtirildi" bo'lsa, sinf albatta tanlanishi kerak va u ota-ona so'ragan parallelda bo'lishi kerak. 1-sinfga ariza berilgan bo'lsa, 5-A ni tanlab bo'lmaydi. Bu tekshiruv model ichida yozilgan, shuning uchun admin panelda ham ishlaydi.

### Forma: `ArizaForm` (`maktab/forms.py`)
- `telefon_tekshir()` umumiy funksiyaga chiqarildi, endi aloqa formasi ham, ariza formasi ham shundan foydalanadi (bitta kod, ikki joy).
- `clean_tugilgan_sana`: sana kelajakda bo'lmasin, yoshi 5 dan 18 gacha bo'lsin.
- `clean()`: shu bola uchun ochiq ariza bo'lsa, ikkinchisi qabul qilinmaydi (ota-ona tugmani ikki marta bosib yuborsa ham).
- Rozilik modelda majburiy emas, formada esa majburiy (`required = True`).
- `type="date"` va `max=bugun`: telefonda kalendar chiqadi, kelajakdagi kunni tanlab bo'lmaydi.

### View: sessiya
Yuborilgandan keyin ariza raqami **sessiyada** saqlanadi va sahifa `redirect` qilinadi. Sabablari:
- manzilda (URL) hech qanday shaxsiy ma'lumot ko'rinmaydi;
- sahifa yangilansa, ariza ikkinchi marta yuborilmaydi;
- `/ariza/yuborildi/` ga to'g'ridan-to'g'ri kirilsa, foydalanuvchi formaga qaytariladi.

### Admin: "Qabul arizalari"
- Holat va sinf bo'yicha filtr, ism yoki telefon bo'yicha qidiruv.
- Ota-ona yozgan maydonlarni faqat o'qish mumkin (`readonly_fields`), ma'muriyat faqat qaror qismini to'ldiradi.
- Ommaviy amallar: "Ko'rib chiqilmoqda deb belgilash", "Rad etish".
- Admin o'zi ariza qo'sha olmaydi (`has_add_permission = False`), arizani faqat ota-ona yuboradi.

### Dizayn
- **Blanka:** haqiqiy ariza qog'ozidek, yuqori o'ngda "29-maktab direktoriga, ota-ona (vasiy)dan", o'rtada "Ariza".
- **Eslatma:** yopishqoq lenta bilan qadalgan sariq qog'oz, qabulga olib kelinadigan hujjatlar ro'yxati. Telefonda formadan oldin chiqadi.
- **Tasdiq sahifasi:** ko'k siyohli katta muhr "Ro'yxatga olindi" va ariza raqami.
- `_maydon.html`: bitta maydonni (yorliq, maydon, yordamchi matn, xato) chizadigan qayta ishlatiladigan bo'lak.
- Bosh sahifadagi asosiy tugma endi "Ariza topshirish".
- Menyuga 7-band qo'shilgach, 1280px da "Aloqa" ikkinchi qatorga tushib qoldi. Bandlar ixchamlashtirildi, 1100px dan tor ekranda menyu "Menyu" tugmasiga yig'iladigan qilindi.

### Sozlama
`settings.py` → `MAKTAB["ariza_muddati"] = "3 ish kuni"`: ma'muriyat qancha vaqtda qo'ng'iroq qiladi (TODO: haqiqiy muddatni yozing).

> **Saboq:** brauzerda muddat chiqmay, "ko'rib chiqib, ichida" degan matn ko'rindi. Kod to'g'ri edi: ishlab turgan server `settings.py` o'zgarganini sezmagan ekan. Serverni qayta ishga tushirish yetarli bo'ldi. Sozlamani o'zgartirgandan keyin sahifada natija ko'rinmasa, serverni qayta yoqing.

### Testlar: jami 20 ta, hammasi o'tdi
8 ta yangi test: to'g'ri ariza saqlanib raqam chiqishi, noto'g'ri telefon, kelajakdagi sana, rozilik berilmagan holat, bir bola uchun ikki marta yuborish, yuborildi sahifasiga to'g'ridan-to'g'ri kirish, joylashtirishda sinf tekshiruvi.

Brauzerda ham to'liq yo'l sinab ko'rildi: xato telefon va rozilik belgisisiz yuborilganda ikkala xato ham chiqdi, to'g'ri yuborilganda 2026-0001 raqamli muhr chiqdi. Sinov arizasi keyin bazadan o'chirildi.

---

## 18-qadam: Saytni Render'ga chiqarishga tayyorlash (24/7)

Kompyuterdagi `runserver` faqat o'qituvchi uchun. Internetda sayt boshqa yo'l bilan ishlaydi:

| Kompyuterda | Render'da |
|---|---|
| `runserver` | **gunicorn**: bir vaqtda ko'p odamga javob beradi |
| SQLite fayl | **PostgreSQL** (`DATABASE_URL`) |
| Django CSS'ni o'zi beradi | **WhiteNoise**: CSS siqilgan holda, nomida hash bilan beriladi |
| `DEBUG = True` | `DEBUG = False`, xato sahifalarida kod ko'rinmaydi |

### O'zgargan va yangi fayllar
- `settings.py`: `RENDER` muhit o'zgaruvchisi bor bo'lsa, production rejimi yoqiladi. `SECRET_KEY` koddan emas, muhitdan olinadi. HTTPS majburiy, cookie'lar faqat HTTPS orqali yuboriladi.
- `build.sh`: Render har yangi kodda shuni bajaradi: paketlar, `collectstatic`, `migrate`, `namuna` (baza bo'sh bo'lsa) va admin.
- `render.yaml`: "Blueprint". Render shu fayldan saytni o'zi sozlaydi.
- `/salomatlik/`: "ok" deb javob beradigan yengil sahifa.
- `.gitattributes`: `build.sh` doim LF bilan saqlanadi. Windows'ning CRLF'i bilan Linux'da `bash` ishlamay qoladi.

### Uxlash rejimi
Render'ning bepul serveri 15 daqiqa hech kim kirmasa uxlab qoladi, keyingi kirishda ~50 soniya kutish bo'ladi. Buni o'chirishning ikki yo'li bor:
1. `render.yaml` da `plan: starter` (~$7/oy): server umuman uxlamaydi.
2. Bepul tarifda: UptimeRobot har 5 daqiqada `/salomatlik/` ga kiradi va server uyg'oq qoladi. Bepul tarif oyiga 750 soat beradi, bitta sayt uchun bu yetadi.

> **Saboq:** bepul serverda disk vaqtinchalik. Har deploy yoki qayta ishga tushishda SQLite fayli o'chadi va arizalar ham yo'qoladi. Shuning uchun baza tashqarida bo'lishi kerak (PostgreSQL). Admin orqali yuklangan rasmlar ham shu sababli saqlanib qolmaydi.

### Tekshiruv
- Testlar: 21 ta (yangisi `/salomatlik/`), hammasi o'tdi.
- Production rejimida: `collectstatic` 128 fayl, sahifalar 200, CSS `style.8e180100d4d6.css` nomi bilan, begona domen 400.
- `check --deploy`: faqat HSTS subdomen va preload ogohlantirishlari qoldi. Ular `onrender.com` uchun ataylab yoqilmagan.

### Xavfsizlik tuzatishi: takror ariza
Avval forma "bu farzand uchun ariza allaqachon yuborilgan" deb javob berardi. Sayt internetga chiqqach, begona odam istalgan bolaning ismi va tug'ilgan sanasini yozib, shu bola maktabga ariza topshirganini bilib olishi mumkin edi. Bunga ma'lumot "oshkor qiluvchi" (oracle) deyiladi.

Endi sayt takror arizani ham oddiy qabul qiladi. Admin ro'yxatida esa yangi **"Takror?"** ustuni bor: shu bola uchun boshqa ochiq ariza bo'lsa, ✔ chiqadi (`Exists` + `OuterRef` bitta so'rovda hisoblaydi). Test ham shunga moslab yangilandi, 21 ta testning hammasi o'tdi.

### Baza: Supabase, alohida sxemada
Supabase'da `public` sxemasidagi jadvallar Data API orqali internetga ochiq bo'ladi: anon kalitga ega odam ularni o'qiy oladi. Shuning uchun Django jadvallari alohida **`sayt29`** sxemasiga yoziladi:
- `maktab/apps.py`: PostgreSQL'ga har ulanishda `CREATE SCHEMA IF NOT EXISTS sayt29` va `SET search_path TO sayt29` bajariladi (`connection_created` signali).
- `settings.py`: `DB_SXEMA` (standart qiymati `sayt29`), ulanish SSL bilan.
- Render'dan Supabase'ga **Session pooler** manzili orqali ulaniladi. To'g'ridan-to'g'ri `db.xxx.supabase.co` manzili faqat IPv6'da ishlaydi, Render esa IPv6'ni qo'llamaydi. Transaction pooler (6543-port) ham to'g'ri kelmaydi: u har so'rovda ulanishni almashtiradi va `SET search_path` saqlanib qolmaydi.

### PostgreSQL bilan haqiqiy sinov
Supabase'ga ulanishdan oldin kompyuterning o'zida vaqtinchalik PostgreSQL (`pgserver`) ishga tushirib sinadik:
- `migrate`: 16 ta jadval `sayt29` sxemasida yaratildi, `public` da birorta ham jadval yo'q.
- `namuna`: 33 sinf, 1008 dars, 37 o'qituvchi. Ikkinchi marta ishga tushirilganda baza buzilmadi.
- 21 ta testning hammasi PostgreSQL'da ham o'tdi.

> **Saboq:** SQLite'da yashirin qolgan xato chiqdi. Bitta yangilik sarlavhasidan yasalgan slug 52 belgi bo'lib, `SlugField` chegarasi (50) dan oshgan edi. SQLite uzunlikni tekshirmaydi, PostgreSQL esa tekshiradi va xato beradi. Tuzatish: `max_length=120` (`0003_slug_uzunroq` migratsiyasi), `slug_yasash` ham 120 belgidan oshirmaydi. Shuning uchun production'dagi bazada sinamasdan deploy qilmaslik kerak.

Render'ga chiqarish yo'riqnomasi: `DEPLOY.md`.

> **Xavfsizlik tuzatishi:** oldin baza ulanishi faqat Render'da shifrlanardi. Kompyuterdan `DATABASE_URL` bilan Supabase'ga ulansa (masalan, migratsiya uchun), parol va arizalar shifrlanmagan holda yuborilardi. Endi har qanday tashqi baza manzilida `sslmode=require` yoqiladi, faqat `localhost` dagi sinov bazasi bundan mustasno.

## 19-qadam: Kod GitHub'da
- `baxromspector-code` akkauntida `maktab29-sayt` reposi yaratildi va kod push qilindi. Keyin u **public** qilindi: Render boshqa GitHub akkauntga bog'langani uchun private repo'ni ko'ra olmadi. Kodda parol yo'q, maxfiy qiymatlar faqat Render sozlamalarida turadi. Public qilishdan oldin commit tarixi bitta commit'ga yig'ildi, shunda shaxsiy email tarixda ko'rinmaydi.
- Saboq: kompyuterda ikkita GitHub akkaunti saqlangan. Git avtomatik ravishda boshqasini tanladi va "Repository not found" xatosi chiqdi. Yechim: remote manziliga akkaunt nomini yozish (`https://baxromspector-code@github.com/...`).
- Public repo'da Render avtomatik yangilay olmaydi. Yangi kod push qilingach, Render panelida **Manual Deploy** bosiladi.

## 20-qadam: Render'da birinchi ishga tushirish
- Render'dagi Blueprint'ga public repo manzili berildi. `render.yaml` o'qildi, `maktab29` web service yaratildi.
- `DATABASE_URL` hali berilmagan, shuning uchun sayt vaqtincha Render serveridagi SQLite bilan ishlaydi. Kamchiligi: server qayta ishga tushsa, kelgan arizalar o'chib ketadi. `DATABASE_URL` qo'shilishi bilan sayt Supabase'ga o'tadi.
- Tuzatish: SSL talabi endi faqat tashqi baza manzili berilganda qo'yiladi. Oldin `RENDER` bo'lsa SQLite'ga ham `sslmode` berilardi va sayt ishga tushmasdi.
- **Natija:** sayt https://maktab29.onrender.com da ishlayapti. Tekshiruvda 9 ta sahifaning hammasi 200 qaytardi, yo'q sahifa 404 berdi, http so'rovlari https'ga yo'naltirildi. CSS hash nom bilan beriladi, HSTS va X-Frame-Options sarlavhalari bor, jadvalda 33 sinfning hammasi chiqdi.

### Qolgan ishlar (parol kerak, shuning uchun foydalanuvchi o'zi qiladi)
1. Render → `maktab29` → **Environment** bo'limida `DATABASE_URL` ga Supabase'ning Session pooler manzilini parol bilan yozish:
   `postgresql://postgres.<loyiha-id>:PAROL@aws-0-eu-central-1.pooler.supabase.com:5432/postgres`
   Parolni direktor botining Render'dagi Environment bo'limidan olish mumkin.
2. Shu yerda `DJANGO_SUPERUSER_PASSWORD` ga admin parolini yozish.
3. **Save, rebuild and deploy** tugmasini bosish. `build.sh` Supabase'da jadvallarni yaratadi, sinflarni to'ldiradi va `direktor` adminini ochadi.
4. UptimeRobot'da `https://maktab29.onrender.com/salomatlik/` manziliga har 5 daqiqada ping qo'yish.

## 21-qadam: Admin panelda o'quvchilar bazasi
1033 nafar o'quvchini kiritish va tez topish uchun.

### Model: `Oquvchi`
- Maydonlar: familiya, ism, otasining ismi, sinf, jinsi, tug'ilgan sana, ota-ona telefoni, "Maktabda o'qiydi".
- `on_delete=PROTECT`: ichida o'quvchi bor sinfni o'chirib bo'lmaydi, shuning uchun o'quvchilar tasodifan yo'qolmaydi.
- Ketgan o'quvchi o'chirilmaydi, "faol emas" deb belgilanadi va tarixi saqlanib qoladi.
- O'quvchilar ma'lumoti saytda ko'rinmaydi, faqat admin panelda. Bu bolalarning shaxsiy ma'lumoti.

### Admin: O'quvchilar
- **Filtrlar:** sinf raqami (1–11 parallel), aniq sinf, jinsi, faolligi.
- **Qidiruv:** familiya, ism, otasining ismi, telefon. "Karimov Aziz" deb ikki so'z yozsa ham topadi.
- **Amallar:** tanlanganlarni boshqa sinfga o'tkazish (masalan, yil oxirida), "maktabdan ketgan" deb belgilash, Excel'ga yuklab olish.
- **Sinflar sahifasi:** har bir sinf yonida "31 nafar" havolasi turadi, u o'sha sinf ro'yxatini ochadi.
- Bosh sahifadagi o'quvchilar soni endi bazadan olinadi (`SimpleLazyObject`: so'rov faqat son kerak bo'lganda yuboriladi).

### Excel'dan yuklash (`maktab/oquvchi_import.py`)
Ikki qadamda ishlaydi:
1. **Tekshirish.** Fayl o'qiladi va natija ko'rsatiladi: nechta tayyor, sinflar bo'yicha taqsimot, birinchi 15 qator, xatolar, takrorlar. Bazaga hali hech narsa yozilmaydi.
2. **Tasdiqlash.** Hammasi bitta tranzaksiyada yoziladi: yo hammasi saqlanadi, yo hech biri.

Turli ko'rinishdagi ro'yxatlarni tushunadi:
- F.I.Sh. bitta ustunda yoki "Familiya", "Ism", "Otasining ismi" alohida ustunlarda.
- Sinf ustunda yoki har bir sinf alohida varaqda (varaq nomi "5-A").
- Sarlavhalar lotin, kirill yoki rus tilida bo'lishi mumkin. Sarlavhadan oldingi "29-maktab o'quvchilari" kabi qatorlar o'tkazib yuboriladi.
- Sinf nomlari: "5 «а»", "5А", "7-В sinf" ko'rinishlari "5-A", "7-V" ga aylantiriladi. Kirill "В" bu V, lotin "B" bu B.
- Fayl turi .xlsx yoki .csv. CSV UTF-8 yoki Windows-1251 kodlashda, `;` yoki `,` bilan ajratilgan bo'lishi mumkin.
- Qayta yuklanganda bazada bor o'quvchilar o'tkazib yuboriladi.

> **Saboq:** 1033 nafar soxta o'quvchi bilan sinaganda 7 nafari "takror" deb tashlab yuborildi: bir sinfda bir xil F.I.Sh.li ikki bola bor edi. Haqiqiy ro'yxatda bu bolalardan biri yo'qolib qolardi. Endi takror F.I.Sh., sinf va **tug'ilgan sana** birga mos kelsagina hisoblanadi. Tashlab yuborilganlar ham nomma-nom ko'rsatiladi.

### Sinflar tartibi
Sinflar "1-A, 1-B, 10-A, 11-A, 2-A..." tartibida chiqardi, chunki ular matn sifatida saralanardi. Endi `Meta.ordering` chiziqchagacha bo'lgan qismni songa aylantirib saralaydi. Shu sababli sinf nomi faqat "5-A" ko'rinishida bo'lishi shart (`RegexValidator`). Aks holda "5A" kabi nom PostgreSQL'da xato berardi.

### Maxfiylik
- `.gitignore` ga `*.xlsx`, `*.xls`, `*.csv` qo'shildi. Repo public, shuning uchun o'quvchilar ro'yxati unga hech qachon tushmasligi kerak.
- Ma'lumot faqat bazada saqlanadi (Supabase, API'dan yashirin `sayt29` sxemasi).

### Tekshiruv
- 34 ta test (13 tasi yangi) SQLite'da ham, PostgreSQL'da ham o'tdi.
- Brauzerda 1033 nafar soxta o'quvchi yuklandi: filtr va qidiruv ishladi, sinflar bo'yicha sonlar to'g'ri chiqdi. Keyin soxta ma'lumotlar o'chirildi.

### Xavfsizlik tuzatishlari (avtomatik tekshiruvdan keyin)
- "Sinfga o'tkazish" va "Ketgan deb belgilash" amallari endi faqat tahrirlash huquqi bor xodimga ishlaydi (`permissions=["change"]`). Faqat ko'rish huquqi bor kotiba ularni bajara olmaydi.
- Excel'ga yuklab olishda `=`, `+`, `-`, `@` bilan boshlanadigan qiymat oldiga `'` qo'yiladi. Aks holda Excel uni formula sifatida bajarib yuborardi ("formula injection").
- Sinfni avtomatik yaratish uchun "sinf qo'shish" huquqi kerak. Yangi sinf nomi `full_clean()` bilan tekshiriladi, lotinga mos harfi yo'q kirill harflari (masalan "Ё") rad etiladi.
- Fayl cheklovlari: ko'pi bilan 10 000 qator va 30 ustun. .xlsx ichidagi ma'lumot jami 50 MB dan oshmasligi kerak (zip-bomba himoyasi). Buzuq fayl tushunarli xabar bilan rad etiladi.
- Testlar: 37 ta, hammasi o'tdi.

## 22-qadam: Haqiqiy o'quvchilar ro'yxati (Telegram'dagi suratlardan)
- Manba: Telegram Saved Messages'dagi 34 ta `.HEIC` surat. Ular eMaktab jurnalining ekrandan olingan rasmlari.
- HEIC'ni JPG'ga aylantirish uchun alohida vositalar muhitida `pillow-heif` ishlatildi. Ism ustuni kesib olinib, kattalashtirib o'qildi.
- Natija: **32 ta sinf, 1001 nafar o'quvchi**. Ro'yxat `oquvchilar_29maktab.xlsx` faylida saqlandi. U `.gitignore` da, shuning uchun repoga tushmaydi.
- Sinf harflari faqat A/B/V emas ekan: **2-D** va **5-G** sinflari ham bor. Import ularni avtomatik yaratdi.
- Ro'yxat bazaga import moduli orqali yuklandi: `tahlil_qil` tekshirdi, `saqlash` yozdi. Bir sinfda jurnalning o'zida ikki marta bir xil yozilgan o'quvchi bor edi. Tekshiruv uni takror deb tashlab yuborardi, shuning uchun u qo'lda qo'shildi.
- Taxminan 200 ta ism jurnalda kirillcha yozilgan. Ular lotinga o'girildi va Excel'dagi "Izoh" ustunida belgilandi.
- Xira o'qilgan 35 ta qator Excel'da sariq rang bilan belgilandi. Ularni jurnal bilan solishtirib tekshirish kerak.

> **Saboq:** ekrandagi jadvalni telefonda suratga olganda "moire" (to'lqinsimon chiziqlar) paydo bo'ladi. Kontrastni oshirish ularni kuchaytirib yubordi. Eng yaxshi natijani rasmni o'z holicha, yetarli o'lchamda kesib olish berdi.

## 23-qadam: Admin panel dizayni (sayt uslubida)
Admin panel endi saytning o'zidek: charm, qog'oz, manila papka va latun.

### Fayllar
- `templates/admin/base_site.html`: har bir admin sahifasining "qobig'i". Unda latun "29" tangasi, "29-maktab / Boshqaruv paneli" yozuvi, shriftlar (PT Serif, Onest) va `admin.css` ulanadi. Tungi rejim o'chirilgan, panel doim bir xil ranglarda.
- `templates/admin/login.html`: kirish sahifasi **charm muqovali sinf jurnali** ko'rinishida. Muqova chetida tikuv, latun tanga va "bosilgan" oltinrang nom bor, ichida qog'oz varaqqa login va parol yoziladi. Xato xabari qisqa va o'zbekcha.
- `maktab/static/maktab/admin.css`: Django admin CSS o'zgaruvchilari (`--primary`, `--header-bg`...) qayta belgilandi. Qo'shimcha bezaklar:
  - sarlavha: tikuvli charm;
  - bo'lim yorliqlari: manila;
  - jadvallar: daftar qatorlari;
  - tugmalar: bo'rtma charm;
  - chap menyuda tanlangan bo'lim: latun xatcho'p.
- `config/settings.py`: `TEMPLATES['DIRS'] = [BASE_DIR / 'templates']`, shunda bizning shablonlar Django'nikidan oldin topiladi. `LOCALE_PATHS` ham qo'shildi.
- `locale/uz/`: Django'ning o'zbekcha tarjimasida yo'q yoki xato 40 dan ortiq yozuv. Masalan: "Select O'quvchi to change" → "O'quvchi ro'yxati", "O'quvchiqo'shish" → "O'quvchi qo'shish", "Users" → "Xodimlar".
- `admin.py`: bo'limlar endi alifbo bo'yicha emas, muhimligi bo'yicha turadi. "Maktab" birinchi, uning ichida esa O'quvchilar, Arizalar va Sinflar tepada.

> **Saboq:** Django admin har sahifaga o'z CSS'ini (`login.css`, `forms.css`, `changelists.css`) **bizning faylimizdan keyin** ulaydi. Bir xil kuchdagi selektorda keyingisi yutadi, shuning uchun ba'zi bezaklar "yo'qolib qoldi". Masalan "SAQLASH" katta harflarda chiqdi, kirish qutisi chapga surildi. Yechim: selektor oldiga `body` qo'shib, uni kuchliroq qilish.

### Tekshiruv
- Kirish sahifasi, bosh sahifa, o'quvchilar ro'yxati (filtr bilan), o'quvchi kartasi va Excel yuklash sahifasi brauzerda 1366px va 375px (telefon) kenglikda ko'rildi. Gorizontal siljish yo'q.
- Testlar: 40 ta (3 tasi yangi), hammasi o'tdi. Production yig'ilishida `admin.css` hash nom bilan beriladi.

## 24-qadam: Yangi alifbo (2021-yilgi loyiha)
Saytdagi barcha ko'rinadigan matn shu alifboga o'tkazildi: **sh → ş, ch → ç, g' → ğ, o' → ō** (bosh harflarda Ş Ç Ğ Ō).
- `maktab/alifbo.py`: `yangi_alifbo()` va teskari `eski_alifbo()`. "Is'hoq" kabi tutuqli so'zlarga va `&shy;` kabi HTML belgilarga tegmaydi.
- 22 ta fayl skript bilan o'girildi: shablonlar, model nomlari, formalar, xabarlar, admin, sozlamalar. Skript faqat odam o'qiydigan matnni o'zgartirdi. Kod nomlari (`fish`, `charm`, `ish_vaqti`), `Asia/Tashkent`, HTTP sarlavhasi va model nomlari joyida qoldi. O'zgargan 226 ta so'z ro'yxati qo'lda ko'zdan kechirildi.
- Django'ning o'zbekcha tarjimalari (508 + 49 yozuv) yangi alifboda qayta yig'ildi. Natijada sana "19-dekabr, şanba", admin "Çiqiş", "Ōquvçi rōyxati" ko'rinishida chiqadi.
- Excel import sarlavhalarni ikkala alifboda ham taniydi. Yangilik havolalari (slug) oddiy lotinda qoladi.
- O'quvchilarning ismlari **o'zgartirilmadi**: ular rasmiy hujjat va eMaktab'dagidek qoladi.
- Migratsiya: `0007_yangi_alifbo`, faqat yorliqlar o'zgardi.

## 25-qadam: Android telefonlarda tez va silliq ishlash
O'lchov: sahifaning eng og'ir qismi shriftlar edi. Ular Google'dan 8 ta fayl, jami ~264 KB bo'lib, ikki xil tashqi serverga ulanishni talab qilardi.
- **Shriftlar saytning o'zidan** (`maktab/static/maktab/shrift/`, `shrift.css`). Har bir faylda faqat kerakli harflar qoldi (lotin, ş ç ğ ō, tinish belgilari), ekranda ko'rinmaydigan xinting olib tashlandi: **264 KB → 107 KB**. Eng kerakli 2 ta shrift `preload` bilan oldindan yuklanadi.
- **Bosh sahifa jami 116 KB**, tashqi serverga birorta so'rov yo'q.
- **Rasmlar:** `maktab/rasm.py` (`KichikRasmField`). Admin telefondan 4–5 MB surat yuklasa, u saqlanishdan oldin eng uzun tomoni 1600 px gacha kichraytiriladi, to'g'ri buriladi va JPEG 82% sifatda siqiladi. Rasm teglariga `decoding="async"` qo'shildi.
- **Tegish:** `touch-action: manipulation`, shuning uchun bosilganda ikki marta bosib kattalashtirishni kutmaydi. Telefonda e'lon qog'ozi bosilgandan keyin "ko'tarilgan" holatda qotib qolmaydi (`@media (hover: none)`). Kichik ekranda katta xira soyalar yengillashtirildi.
- **Siqish:** `Brotli` o'rnatildi, endi WhiteNoise CSS'ni brotli bilan ham siqadi.
- `<meta name="theme-color">`: Android brauzerining tepa qismi charm rangida bo'ladi.

### Tekshiruv
- Testlar: 43 ta (alifbo va rasm kichraytirish uchun yangilari bilan), hammasi o'tdi.
- 7 ta ochiq sahifada eski yozuvdagi so'z qolmagan. Telefon kengligida (375px) gorizontal siljish yo'q.

> **Xavfsizlik tuzatishi (rasm):** kichik fayl ichiga ochilganda gigabaytlab xotira oladigan rasm ("dekompressiya bombasi") yashirilishi mumkin. Endi rasm o'lchami to'liq ochishdan oldin, faqat sarlavhadan tekshiriladi: eng ko'pi 40 megapiksel. Oshsa, admin formada tushunarli xato chiqadi. JPEG'lar kichraytirilgan holda o'qiladi (`draft`), shuning uchun xotira kam sarflanadi. Testlar: 44 ta, hammasi o'tdi.

## 26-qadam: Jonli xarita
- **Manzil topildi:** "Buxoro viloyati, Romitan tumani, Chelongʻu QFY, Toshmachit qishlogʻi". Manbalar: davlat aktivlari reyestri va EduStats katalogi. Sozlamalardagi namuna manzil almashtirildi.
- **Nuqta:** OpenStreetMap'da 29-maktab nomi bilan belgilanmagan. Romitan tumanidan atigi 11 ta maktab kiritilgan, ular orasida Chelongʻu qishlog'ida turgan nomsiz maktab binosi bor (39.877573, 64.294395). Shu nuqta olindi. **TODO:** xaritada tekshirib, kerak bo'lsa `settings.MAKTAB["xarita"]` ni tuzatish.
- `_xarita.html`: OpenStreetMap xaritasi devorga lenta bilan yopishtirilgan qog'oz ko'rinishida. Uni surish va kattalashtirish mumkin. Ostida manzil va uchta tugma:
  - **Yo'l topish** (`geo:`): telefondagi xarita ilovasini ochadi. Kompyuterda bu havola ishlamaydi, shuning uchun u yerda yashiriladi;
  - **Yandex Xaritalar** va **Google Maps**.
- Xarita bosh sahifa ("Bizni qanday topish mumkin") va "Aloqa" sahifasida turadi.
- **Telefonda tezlik:** xarita sahifa ochilganda yuklanmaydi. U foydalanuvchi shu joyga 300 px qolganda yuklanadi (`IntersectionObserver`). Brauzerning o'z `loading="lazy"` qoidasi xaritani 1–2 ming piksel oldindan yuklab yuborardi.
- Havolalar `context_processors.py` da bir marta hisoblanadi. Nuqta berilmasa, xarita umuman chiqmaydi.
- Testlar: 46 ta, hammasi o'tdi.

## 27-qadam: Hudud nomi (Buxoro viloyati, Romitan tumani)
Manzilda hudud bor edi, lekin u faqat pastki qismda va "Aloqa" sahifasida ko'rinardi. Endi u ko'zga tashlanadigan joylarda ham bor:
- `settings.MAKTAB`: `hudud` ("Buxoro viloyati, Romitan tumani") va `rasmiy_nomi` ("Buxoro viloyati Romitan tumani 29-sonli umumiy ōrta ta'lim maktabi").
- **Sarlavha:** logo ostidagi kichik yozuv endi hudud.
- **Bosh sahifa:** katta nom ustida hudud turadi.
- **Brauzer tab nomi, qidiruv tavsifi (meta), pastki qism, "Maktab haqida":** to'liq rasmiy nom.
- **Admin kirish sahifasi:** jurnal muqovasida hudud yozilgan.
- Tekshiruv: telefonda (375px) gorizontal siljish yo'q, kompyuterda (1280px) menyu bir qatorda. Testlar: 47 ta, hammasi o'tdi.

## 28-qadam: Admin panelda qulay filtrlash va ish
- **Bosh sahifada qisqa hisobot:** to'rtta manila kartochka. Ularda faol o'quvchilar, yangi arizalar, o'qilmagan xabarlar va sinflar (o'quvchisizlari bilan) soni ko'rinadi. Kartochkani bosish tegishli ro'yxatni darhol filtrlangan holda ochadi. Ko'rilishi kerak bo'lgan narsa bor kartochka qizil chiziq bilan ajraladi. Kod: `admin.py` da `_statistika()`, `templates/admin/index.html`.
- **Filtrlar tugmacha ko'rinishida** (`filtr_chiplar.html`): uzun ro'yxat o'rniga "5-sinf (120)", "5-A (28)" kabi ixcham tugmachalar. Telefonda bosish oson. `show_facets = ALWAYS` har bir variant yonida sonini ko'rsatadi.
- **Aqlli sinf filtri:** parallel tanlansa (masalan 5-sinf), "Sinf" filtrida faqat 5-A, 5-B, 5-V, 5-G chiqadi. O'quvchisiz sinflar ko'rsatilmaydi.
- **O'quvchilar ro'yxati:**
  - sinf manila belgi bo'lib chiqadi, bosilsa o'sha sinf ro'yxati ochiladi;
  - "Yoşi" ustuni tug'ilgan sanadan hisoblanadi;
  - qidiruv ostida ko'rsatma bor ("Karimov Aziz" deb yozsa ham topadi).
- **Arizalar:** holat rangli belgi bilan ko'rsatiladi: yangi qizil, ko'rib chiqilmoqda sariq, joylashtirildi yashil, rad kulrang.
- Tarjima: "Show all" endi "Hammasini kōrsatiş".

> **Saboq:** o'quvchisi bor sinflarni `oquvchilar__isnull=False` bilan tanlaganda har bir o'quvchi uchun alohida qator qaytdi: "1-A" 34 marta chiqdi. `distinct()` sinflarning songa aylantirib saralanishi bilan birga ishonchsiz. Yechim: `pk__in=Oquvchi.objects.values("sinf_id")`, ya'ni ichki so'rov.

- Tekshiruv: kompyuter (1366px) va telefon (375px) kengligida ko'rildi, gorizontal siljish yo'q. Sinov arizalari keyin o'chirildi. Testlar: 50 ta, hammasi o'tdi.

> **Xavfsizlik tuzatishi (hisobot):** bosh sahifadagi kartochkalar har bir xodimga ko'rinardi, hatto o'sha bo'limga ruxsati bo'lmasa ham. Masalan, faqat yangiliklar bilan ishlaydigan xodim o'quvchilar va arizalar sonini ko'rardi. Endi har bir kartochka faqat `view_<model>` huquqi bor xodimga chiqadi. Testlar: 51 ta, hammasi o'tdi.

## 29-qadam: O'quvchilar ro'yxatida sodda filtr va tartib
Foydalanuvchi: "filtr va saralash juda qiyin". O'ng tomondagi to'rt guruhli filtr va ustun sarlavhasidagi kichik strelkalar chalkash edi.
- **Hammasi ro'yxat tepasidagi bitta panelda** (`admin/maktab/oquvchi/change_list.html`):
  - **Sinf:** katta tugmalar "Barçasi, 1, 2 … 11". Raqam bosilsa, ostida shu raqamdagi sinflar o'quvchilar soni bilan chiqadi: "5-A 28, 5-B 31…";
  - **Tartib:** "Sinf bōyiça", "Familiya (A–Z)", "Yoşi bōyiça";
  - **Kōrsatiş:** "Hammasi", "Maktabda ōqiydi", "Ketganlar".
  - Tanlangan tugma charm rangda ajralib turadi.
- O'ng tomondagi eski filtr paneli o'quvchilar sahifasida yashirildi. U kodda qoldi, chunki panel tugmalari shu filtrlar orqali ishlaydi.
- **Odatiy tartib endi sinf, keyin familiya.** Sinflar raqam bo'yicha saralanadi: 2-A 10-A dan oldin keladi. Buning uchun har bir yozuvga `_sinf_tartib` qo'shiladi ("05" + "5-A" → "055-A").

> **Saboq:** Django `ModelAdmin.get_queryset()` saralashni annotatsiyadan **oldin** qo'llaydi, shuning uchun `_sinf_tartib` topilmadi. Yechim: `get_queryset`ni o'zimiz yozish, ya'ni avval `annotate`, keyin `order_by`.

> **Saboq 2:** PostgreSQL sinovida `namuna` yiqildi. Sababi Windows konsoli (cp1252) yangi alifbodagi "ō" harfini chiqara olmagani edi. `manage.py` endi chiqishni UTF-8 ga o'tkazadi. Render (Linux) da bu muammo yo'q edi.

- Tekshiruv: brauzerda 10 → 10-V → "Familiya (A–Z)" yo'li sinab ko'rildi; telefonda (375px) tugmalar katta, gorizontal siljish yo'q. Testlar: 54 ta, SQLite'da ham, PostgreSQL'da ham o'tdi.

## 30-qadam: Qidiruvda jonli takliflar (Google'dagidek)
O'quvchilar ro'yxatidagi qidiruv maydoniga harf yozilishi bilan pastda mos o'quvchilar chiqadi.
- **Server:** `/admin/maktab/oquvchi/taklif/?q=...` JSON qaytaradi (`OquvchiAdmin.taklif_view`):
  - har bir so'z familiya, ism yoki otasining ismi boshiga mos kelishi kerak, shuning uchun "kar az" Karimov Aziz'ni topadi; bosh qismdan topilmasa, so'z ichidan qidiriladi;
  - eng mosi tepada: avval familiyasi mos kelganlar, keyin ismi, so'ng otasining ismi;
  - yangi alifboda yozilsa ham topadi: "Şahnoza" → Shahnoza;
  - ko'pi bilan 8 ta natija; faqat ko'rish huquqi bor xodim uchun.
- **Brauzer** (`admin_taklif.js`):
  - so'rov yozish to'xtagach 180 ms kutib yuboriladi, har bir tugmaga emas;
  - mos qism qalin bilan ajratiladi, yonida sinf belgisi;
  - ↑ ↓ bilan tanlanadi, Enter o'quvchi kartasini ochadi, Esc yopadi;
  - oxirgi qator "hammasini qidiriş", u oddiy qidiruvni bajaradi;
  - ismlar `textContent` bilan chiziladi, shuning uchun ism ichidagi belgi HTML bo'lib ishlamaydi.
- Tekshiruv: brauzerda "shod" yozilganda 8 ta taklif chiqdi, strelka va Enter o'quvchi kartasini ochdi. Testlar: 57 ta, hammasi o'tdi.

## 31-qadam: Render'da doimiy baza va admin (hech qanday parolni qo'lda kiritmasdan)
- `render.yaml` ga Render'ning o'z PostgreSQL bazasi (`maktab29-db`, Frankfurt) qo'shildi:
  - `DATABASE_URL` bazadan avtomatik olinadi (`fromDatabase`);
  - admin paroli `DJANGO_SUPERUSER_PASSWORD: generateValue: true`, ya'ni Render o'zi tasodifiy yaratadi. Parol hech qayerga yozilmaydi, uni faqat egasi Render panelidan ko'radi;
  - `ipAllowList: []`: bazaga internetdan ulanib bo'lmaydi, faqat Render ichidagi sayt ulanadi.
- `settings.py`: Render ichki tarmog'idagi baza (xost nomida nuqta yo'q) uchun SSL majburiy emas.
- Blueprint "Manual sync" bilan qo'llandi. Build logida barcha migratsiyalar bajarildi, namuna ma'lumotlar (33 sinf, 37 o'qituvchi, 1008 dars) yozildi va "Superuser created successfully" chiqdi.
- **DIQQAT:** Render'ning bepul bazasi **30 kundan keyin tugaydi** (Render sahifasida aniq sana ko'rsatiladi). Undan oldin pullik rejaga (~$6–7/oy) o'tkazish yoki ma'lumotni boshqa bazaga ko'chirish kerak, aks holda ma'lumotlar o'chadi.
- O'quvchilar ro'yxati repoga qo'yilmaydi (shaxsiy ma'lumot). U admin'da "Excel'dan yuklaş" orqali yuklanadi.
