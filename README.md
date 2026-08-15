# 🏥 MedQueue Tashkent — Smart Healthcare Queue & Clinic SaaS Platform

**MedQueue Tashkent** — shifoxona va klinikalarda tirbandlik va ortiqcha navbatlarni bartaraf etish, shifokor qabuliga onlayn navbat olish, real-vaqtda kutish vaqtini kuzatish hamda bemorlarning tibbiy tarixini raqamli boshqarish uchun yaratilgan to'liq funksional Full-Stack Django veb-platformasi.

---

## 🚀 Tezkor Ishga Tushirish (Quickstart)

Loyiha hech qanday murakkab sozlamalarsiz darhol ishga tushadi:

```bash
# 1. Bog'liqliklarni o'rnatish
pip install -r requirements.txt

# 2. Migratsiyalarni amalga oshirish
python manage.py migrate

# 3. 15+ Mutaxassislik bo'yicha shifokorlar va klinikalarni yuklash
python manage.py seed_doctors

# 4. Serverni ishga tushirish
python manage.py runserver
```

Brauzerda oching: **`http://127.0.0.1:8000/`**

---

## 🐘 PostgreSQL Ma'lumotlar Bazasiga O'tish

Loyihada **PostgreSQL** to'liq qo'llab-quvvatlanadi (`psycopg2-binary` va `python-dotenv`).

### 1. PostgreSQL Baza va Foydalanuvchi Yaratish:
```sql
CREATE DATABASE medqueue_db;
CREATE USER medqueue_user WITH PASSWORD 'xavfsiz_parol_bu_yerga';
GRANT ALL PRIVILEGES ON DATABASE medqueue_db TO medqueue_user;
```

### 2. `.env` Faylini Sozlash:
`.env.example` faylidan nusxa olib `.env` yarating:
```bash
cp .env.example .env
```
`.env` fayli ichida quyidagi sozlamalarni kiriting:
```env
DB_ENGINE=django.db.backends.postgresql
DB_NAME=medqueue_db
DB_USER=medqueue_user
DB_PASSWORD=xavfsiz_parol_bu_yerga
DB_HOST=localhost
DB_PORT=5432

DJANGO_SECRET_KEY=django-insecure-medqueue-super-secret-key-2026
DJANGO_DEBUG=True
```

### 3. Migratsiya va Ma'lumotlarni Yuklash:
```bash
# Bazaga barcha jadvallarni qurish
python manage.py migrate

# Saqlangan backup ma'lumotlarni tiklash
python manage.py loaddata backup.json

# Yoki yangi demo ma'lumotlarni generatsiya qilish
python manage.py seed_demo_data
```

---

## 🔑 Tizimdagi Hisoblar (Standard Login Credentials)

Kirish sahifasi ([`/accounts/login/`](http://127.0.0.1:8000/accounts/login/)) orqali quyidagi hisoblar bilan tizimga kirish mumkin:

| Rol | Username / Email | Parol | Tavsif |
|---|---|---|---|
| **Bemor (Patient)** | `patient` yoki `patient@medqueue.uz` | `pass1234` | **Anvar Rahimov** — Talon: `A-024` (Hozir navbatda!) |
| **Shifokor (Doctor)** | `doctor` yoki `doctor@medqueue.uz` | `pass1234` | **Dr. Jamshid Karimov** (Kardiolog, Akfa Medline, 204-xona) |
| **Admin (Superuser)** | `admin` yoki `admin@medqueue.uz` | `pass1234` | **Alisher Usmonov** — Bosh analitika, shifokorlar boshqaruvi |

> Yangi bemorlar [`/accounts/register/`](http://127.0.0.1:8000/accounts/register/) orqali o'zlari ro'yxatdan o'tishlari mumkin (avtomatik `patient` roli beriladi). Shifokorlar esa faqat Admin tomonidan yaratiladi.

---

## 🔥 Eng Muhim Demo Sinovi (Side-by-Side Test)

1. **1-oynada (Bemor ekrani):**
   * Kirish qiling: `patient@medqueue.uz` / `pass1234`
   * Bemor ekranida katta jonli talon ochiladi: **`A-024`** | **`Sizdan oldin: 3 kishi`** | **`~25 min`**
   * Jonli havola: `http://127.0.0.1:8000/appointments/queue/A-024/`

2. **2-oynada (Shifokor ekrani - Incognito yoki boshqa brauzer):**
   * Kirish qiling: `doctor@medqueue.uz` / `pass1234`
   * Shifokor boshqaruv paneli: `http://127.0.0.1:8000/dashboard/doctor/`
   * **`[ ➡️ KEYINGI BEMOR (NEXT PATIENT) ]`** tugmasini bosing.

3. **Natija:**
   * Bemor ekranida hech qanday sahifani yangilamasdan (no-reload) real-vaqtda:
   * **`3 kishi` ➔ `2 kishi` ➔ `1 kishi` ➔ `🔔 SIZNING NAVBATINGIZ! XONAGA KIRING (204-xona)`**
   * Ovozli tibbiy signal (Audio Chime) va mobil tebranish (Vibration) avtomatik ishlaydi!

---

## 🌟 Asosiy Imkoniyatlar va Modullar

### 1. 🧑‍⚕️ Bemor (Patient)
* ⚡️ **Onlayn Navbat Olish**: Toshkent klinikasi, shifokori va qulay vaqtni tanlash.
* 📱 **Jonli Navbat Taloni (Live Queue Card)**: `A-024` ko'rinishidagi zamonaviy raqamli talon.
* ⏱️ **Kutish Vaqti Hisoblagichi**: Navbatdagi bemorlar soni va daqiqalarni dinamik hisoblash.
* 🤖 **AI Yordamchi ([`/ai-assistant/`](http://127.0.0.1:8000/ai-assistant/))**: Erkin do'stona suhbat, simptom tekshiruvchi va eng kam navbatli shifokorlarni saralab beruvchi aqlli triage.
* 🩺 **Raqamli Tibbiy Pasport**: Qon guruhi, surunkali kasalliklar, allergiyalar, favqulodda aloqa.
* 📋 **Tibbiy Tarix va Retseptlar**: Barcha ko'rik xulosalari va dori-darmonlar (Rx).
* 🧪 **Laboratoriya Tahlillari**: Qon tahlili, biokimyo va EKG ko'rsatkichlari.

### 2. 👨‍⚕️ Shifokor (Doctor / Operator)
* 🖥️ **Shifokor Boshqaruv Paneli**: Bugungi navbat statistikasi (Jami, Kutayotganlar, Tugallangan).
* ⏭️ **`NEXT PATIENT` Boshqaruvi**: Bitta klik bilan keyingi bemorni chaqirish.
* 📝 **Tezkor Konsultatsiya Xulosasi**: Tashxis, davolash rejasi va retseptlarni to'g'ridan-to'g'ri tizimga yozish.
* ⏸️ **Shifokor Holatini O'zgartirish**: `Qabulda`, `Tanaffusda`, `Tugadi`.
* 📺 **Kutish Zali Monitori (TV Display)**: Klinika kutish zalidagi televizorlar uchun fullscreen rejimi.

### 3. 📊 Klinika Administratori (Admin Analytics)
* 📈 **Chart.js Grafiklari**:
  * Soatlik navbat yuklamasi taqsimoti (08:00 - 20:00)
  * Bo'limlar bo'yicha navbat ulushi
  * Haftalik bemorlar dinamikasi
* 👨‍⚕️ **Shifokor Qo'shish & Auto-Credentials**: Admin yangi shifokor qo'shadi, tizim avtomatik unikal username va xavfsiz parol generatsiya qilib beradi.
* 🔒 **Majburiy Parol O'zgartirish**: Shifokor birinchi kirganida shaxsiy parolini belgilaydi.

### 4. 🤖 Telegram Bot Integratsiyasi (`run_telegram_bot`)
* 📱 **1-Klikda Hisob Bog'lash**: Bemor "Share Contact" orqali telefon raqamini yuborishi bilan hisobi avtomatik bog'lanadi (yoki `role='patient'` bilan yaratiladi).
* 🔍 **Shifokor va Klinika Qidirish**: 15+ mutaxassislik bo'yicha shifokorlar va Toshkent klinikalarini inline ko'rish.
* 📅 **Tezkor Navbat Olish**: Bot orqali to'g'ridan-to'g'ri navbat taloni olish.
* 🩺 **Mening Navbatlarim**: Faol talonlar, navbatdagi odamlar soni va taxminiy kutish vaqti.
* 🤖 **AI Yordamchi Triage**: Xuddi saytdagi kabi xavfsiz tibbiy yo'naltiruvchi chat.
* 🔔 **Real-vaqt Bildirishnomalari**: Shifokor qabulga chaqirganda yoki navbatga 1 kishi qolganda avtomatik Telegram xabarnoma!

```bash
# Telegram botni ishga tushirish (Polling rejimi)
python manage.py run_telegram_bot
```

---

## 🛠 Texnologiyalar Steki

* **Backend**: Django 6.0, Django REST Framework (DRF), Python 3.13
* **Telegram Bot**: `python-telegram-bot` v21+, Django Management Command, Django Signals
* **Ma'lumotlar Bazasi**: PostgreSQL / SQLite (avtomatik moslashuvchan)
* **Frontend**: HTML5, Vanilla CSS3 (Custom Design System, High Contrast, Simple Mode), JavaScript (ES6+), Bootstrap 5.3
* **Grafiklar & Vizualizatsiya**: Chart.js
* **Ovoz & Audio Engine**: Web Audio API Chime Synthesizer & Web Speech API
* **API Integratsiya**: REST JSON Endpoints (`/api/v1/queue/status/`, `/api/v1/doctor/next-patient/`, `/api/v1/ai/chat/`)

---

## 🧪 Testlarni Ishga Tushirish

```bash
python manage.py test
```
Barcha 16 ta avtomatlashtirilgan testlar muvaffaqiyatli yakunlanadi (`OK`).

