import random
import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify
from django.db import transaction
from accounts.models import User
from clinics.models import Clinic, Department
from doctors.models import Doctor, Specialty, DoctorSchedule
from appointments.models import Appointment, QueueTicket, QueueLog

class Command(BaseCommand):
    help = "Seeds 15+ comprehensive doctors across all major medical specialties with gender-appropriate avatars."

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Seeding comprehensive multi-specialty doctors with gender-appropriate avatars..."))

        with transaction.atomic():
            # 1. SPECIALTIES
            specialties_data = [
                ('Terapevt (Umumiy amaliyot)', 'terapevt-umumiy-amaliyot', 'bi-capsule', 'Umumiy amaliyot, shamollash, profilaktika va birlamchi tibbiy ko\'rik'),
                ('Stomatologiya', 'stomatologiya', 'bi-shield-plus', 'Tish davolash, plomba, restavratsiya va estetik stomatologiya'),
                ('Ginekologiya va Akusherlik', 'ginekologiya-akusherlik', 'bi-gender-female', 'Ayollar salomatligi, reproduktiv tibbiyot va homiladorlik nazorati'),
                ('Urologiya va Andrologiya', 'urologiya-andrologiya', 'bi-gender-male', 'Buyrak, peshob yo\'llari va erkaklar salomatligi diagnostikasi'),
                ('Oftalmologiya (Ko\'z shifokori)', 'oftalmologiya', 'bi-eye-fill', 'Ko\'rish qobiliyatini tekshirish, ko\'z bosimi va lazer korreksiya'),
                ('LOR (Quloq-burun-tomoq)', 'lor-quloq-burun-tomoq', 'bi-soundwave', 'Otorinolaringologiya, gaymorit, tonzillit va eshitish tekshiruvi'),
                ('Ortopediya va Travmatologiya', 'ortopediya-travmatologiya', 'bi-bandaid-fill', 'Suyak, umurtqa, tizza va bo\'g\'im kasalliklari davolash'),
                ('Dermatologiya va Kosmetologiya', 'dermatologiya-kosmetologiya', 'bi-shield-check', 'Teri kasalliklari, toshma, allergiya va estetik parvarish'),
                ('Endokrinologiya', 'endokrinologiya', 'bi-droplet-fill', 'Qalqonsimon bez, qandli diabet va gormonal disbalans'),
                ('Gastroenterologiya', 'gastroenterologiya', 'bi-virus', 'Oshqozon, ichak, jigar va o\'t pufagi kasalliklari'),
                ('Psixiatriya va Psixologiya', 'psixiatriya-psixologiya', 'bi-puzzle-fill', 'Ruhiy salomatlik, stress, depressiya va psixoterapiya'),
                ('Onkologiya va Mammologiya', 'onkologiya-mammologiya', 'bi-ribbon', 'Erta onkologik skrining, o\'sma diagnostikasi va profilaktika'),
                ('Kardiologiya', 'kardiologiya', 'bi-heart-pulse-fill', 'Yurak-qon tomir kasalliklari, gipertoniya va EKG'),
                ('Pediatriya', 'pediatriya', 'bi-emoji-smile-fill', 'Bolalar salomatligi, emlash va rivojlanish nazorati'),
                ('Nevrologiya', 'nevrologiya', 'bi-activity', 'Bosh og\'rig\'i, uyqusizlik, insult profilaktikasi va nevroz'),
            ]

            specialties_map = {}
            for name, slug_val, icon, desc in specialties_data:
                spec = Specialty.objects.filter(name=name).first()
                if not spec:
                    spec = Specialty.objects.filter(slug=slug_val).first()
                if not spec:
                    spec = Specialty.objects.create(
                        name=name,
                        slug=slug_val,
                        icon=icon,
                        description=desc
                    )
                specialties_map[slug_val] = spec

            # 2. TASHKENT CLINICS
            clinics_info = [
                {
                    'name': 'Akfa Medline',
                    'slug': 'akfa-medline',
                    'tagline': 'O\'rta Osiyodagi eng yirik zamonaviy xususiy tibbiyot markazi',
                    'description': 'Akfa Medline — zamonaviy diagnostika va jarrohlik markazi. Yuqori aniqlikdagi MRT, MSKT va malakali mutaxassislar.',
                    'address': 'Toshkent sh., Olmazor t., Kichik halqa yo\'li, 5A',
                    'district': 'Olmazor',
                    'phone': '+998 (71) 203-30-03',
                    'rating': 4.9,
                    'is_24_7': True,
                },
                {
                    'name': 'Shox Med Center',
                    'slug': 'shox-med-center',
                    'tagline': 'Ko\'p tarmoqli innovatsion tibbiyot va reabilitatsiya markazi',
                    'description': 'Shox Med Center — jahon andozalariga mos keluvchi ko\'p tarmoqli klinika.',
                    'address': 'Toshkent sh., Mirobod t., Nukus ko\'chasi, 29',
                    'district': 'Mirobod',
                    'phone': '+998 (71) 202-02-02',
                    'rating': 4.8,
                    'is_24_7': True,
                },
                {
                    'name': 'Hayat Medical Center',
                    'slug': 'hayat-medical-center',
                    'tagline': 'Siz va oilangiz salomatligi uchun ishonchli markaz',
                    'description': 'Hayat Medical Center — Yunusobod tumanida joylashgan premium tibbiyot majmuasi.',
                    'address': 'Toshkent sh., Yunusobod t., Amir Temur shox ko\'chasi, 45',
                    'district': 'Yunusobod',
                    'phone': '+998 (71) 200-88-00',
                    'rating': 4.9,
                    'is_24_7': False,
                },
                {
                    'name': 'Medion Family Hospital',
                    'slug': 'medion-family-hospital',
                    'tagline': 'Yevropa standartlari asosidagi oilaviy shifoxona',
                    'description': 'Medion — zamonaviy uskunalar bilan jihozlangan ko\'p tarmoqli xususiy tibbiyot markazi.',
                    'address': 'Toshkent sh., Shayxontohur t., Zulfiyaxonim ko\'chasi, 18',
                    'district': 'Shayxontohur',
                    'phone': '+998 (71) 200-00-10',
                    'rating': 4.7,
                    'is_24_7': True,
                },
                {
                    'name': 'City Med Tashkent',
                    'slug': 'city-med-tashkent',
                    'tagline': 'Tezkor diagnostika va sifatli ambulator xizmat',
                    'description': 'City Med — Chilonzor tumanidagi zamonaviy poliklinika va konsultatsiya markazi.',
                    'address': 'Toshkent sh., Chilonzor t., Qatortol ko\'chasi, 12',
                    'district': 'Chilonzor',
                    'phone': '+998 (71) 277-55-44',
                    'rating': 4.8,
                    'is_24_7': False,
                },
                {
                    'name': 'Darmon Servis Med',
                    'slug': 'darmon-servis-med',
                    'tagline': 'Mirzo Ulug\'bek tumanidagi yetakchi diagnostika va ambulatoriya markazi',
                    'description': 'Darmon Servis — yuqori toifali shifokorlar va innovatsion laboratoriya majmuasi.',
                    'address': 'Toshkent sh., Mirzo Ulug\'bek t., Mustaqillik shoh ko\'chasi, 88',
                    'district': 'Mirzo Ulug\'bek',
                    'phone': '+998 (71) 205-00-55',
                    'rating': 4.9,
                    'is_24_7': True,
                },
                {
                    'name': 'Star Med Center',
                    'slug': 'star-med-center',
                    'tagline': 'Yakkasaroy tumanida yuqori sifatli konsultatsiya va davolash',
                    'description': 'Star Med — kardiologiya, stomatologiya va dermatologiya bo\'yicha ixtisoslashgan klinika.',
                    'address': 'Toshkent sh., Yakkasaroy t., Shota Rustaveli ko\'chasi, 54',
                    'district': 'Yakkasaroy',
                    'phone': '+998 (71) 255-33-22',
                    'rating': 4.8,
                    'is_24_7': False,
                },
            ]

            clinics_map = {}
            for c_data in clinics_info:
                clinic, _ = Clinic.objects.get_or_create(
                    slug=c_data['slug'],
                    defaults=c_data
                )
                clinics_map[clinic.slug] = clinic

            # 3. 15+ DETAILED DOCTORS WITH EXPLICIT GENDER AND DISTINCT AVATARS
            doctors_dataset = [
                {
                    'username': 'dr_sardor_terapevt',
                    'fname': 'Sardor',
                    'lname': 'Alimov',
                    'gender': 'male',
                    'phone': '+998901110001',
                    'clinic': 'akfa-medline',
                    'specialty_slug': 'terapevt-umumiy-amaliyot',
                    'title': 'Bosh Terapevt / Oliy toifali shifokor',
                    'room': '101-xona',
                    'exp': 14,
                    'fee': 140000,
                    'time': 15,
                    'prefix': 'T',
                    'rating': 4.9,
                    'bio': 'Umumiy amaliyot, ichki a\'zolar kasalliklari va profilaktik tekshiruvlar bo\'yicha 14 yillik tajribaga ega.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_sardor_alimov&gender=male&clothingColor=blue,sky',
                    'waiting_seed': 2
                },
                {
                    'username': 'dr_nodira_stomatolog',
                    'fname': 'Nodira',
                    'lname': 'Karimova',
                    'gender': 'female',
                    'phone': '+998901110002',
                    'clinic': 'city-med-tashkent',
                    'specialty_slug': 'stomatologiya',
                    'title': 'Shifokor-Stomatolog / Terapevt-ortoped',
                    'room': '105-xona',
                    'exp': 10,
                    'fee': 160000,
                    'time': 20,
                    'prefix': 'S',
                    'rating': 4.9,
                    'bio': 'Zamonaviy og\'riqsiz tish davolash, plombalash va estetik restavratsiya bo\'yicha mutaxassis.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_nodira_karimova&gender=female&clothingColor=teal,sky',
                    'waiting_seed': 1
                },
                {
                    'username': 'dr_malika_ginekolog',
                    'fname': 'Malika',
                    'lname': 'Yoqubova',
                    'gender': 'female',
                    'phone': '+998901110003',
                    'clinic': 'hayat-medical-center',
                    'specialty_slug': 'ginekologiya-akusherlik',
                    'title': 'Oliy toifali Akusher-Ginekolog',
                    'room': '208-xona',
                    'exp': 16,
                    'fee': 180000,
                    'time': 20,
                    'prefix': 'G',
                    'rating': 5.0,
                    'bio': 'Ayollar reproduktiv salomatligi, gormonal tekshiruvlar va homiladorlik parvarishi bo\'yicha tajribali mutaxassis.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_malika_yoqubova&gender=female&clothingColor=pink,sky',
                    'waiting_seed': 3
                },
                {
                    'username': 'dr_aziz_urolog',
                    'fname': 'Aziz',
                    'lname': 'Rahmonov',
                    'gender': 'male',
                    'phone': '+998901110004',
                    'clinic': 'shox-med-center',
                    'specialty_slug': 'urologiya-andrologiya',
                    'title': 'Shifokor Urolog-Androlog / Tibbiyot fanlari nomzodi',
                    'room': '302-xona',
                    'exp': 12,
                    'fee': 175000,
                    'time': 15,
                    'prefix': 'U',
                    'rating': 4.8,
                    'bio': 'Buyrak va peshob yo\'llari kasalliklari, erkaklar salomatligi va andrologik muolajalar.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_aziz_rahmonov&gender=male&clothingColor=sky,blue',
                    'waiting_seed': 2
                },
                {
                    'username': 'dr_nilufar_oftalmolog',
                    'fname': 'Nilufar',
                    'lname': 'Rustamova',
                    'gender': 'female',
                    'phone': '+998901110005',
                    'clinic': 'medion-family-hospital',
                    'specialty_slug': 'oftalmologiya',
                    'title': 'Oliy toifali Oftalmolog-Jarroh',
                    'room': '214-xona',
                    'exp': 11,
                    'fee': 150000,
                    'time': 15,
                    'prefix': 'O',
                    'rating': 4.9,
                    'bio': 'Ko\'rish o\'tkirligini kompyuter tekshiruvi, glaukoma, katarakta diagnostikasi va ko\'zoynak tanlash.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_nilufar_rustamova&gender=female&clothingColor=blue,teal',
                    'waiting_seed': 1
                },
                {
                    'username': 'dr_otabek_lor',
                    'fname': 'Otabek',
                    'lname': 'Zokirov',
                    'gender': 'male',
                    'phone': '+998901110006',
                    'clinic': 'darmon-servis-med',
                    'specialty_slug': 'lor-quloq-burun-tomoq',
                    'title': 'Oliy toifali LOR-shifokor',
                    'room': '112-xona',
                    'exp': 15,
                    'fee': 160000,
                    'time': 15,
                    'prefix': 'L',
                    'rating': 4.9,
                    'bio': 'Quloq, burun, tomoq kasalliklarini endoskopik tekshirish va zamonaviy dori-darmonsiz fizioterapevtik davolash.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_otabek_zokirov&gender=male&clothingColor=teal,sky',
                    'waiting_seed': 2
                },
                {
                    'username': 'dr_botir_ortoped',
                    'fname': 'Botir',
                    'lname': 'Fayzullayev',
                    'gender': 'male',
                    'phone': '+998901110007',
                    'clinic': 'akfa-medline',
                    'specialty_slug': 'ortopediya-travmatologiya',
                    'title': 'Ortoped-Travmatolog / Bosh jarroh',
                    'room': '401-xona',
                    'exp': 18,
                    'fee': 200000,
                    'time': 20,
                    'prefix': 'R',
                    'rating': 5.0,
                    'bio': 'Bo\'g\'imlar artrozi, umurtqa churralari (grija), tizza jarohatlari va artroskopik amaliyotlar.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_botir_fayzullayev&gender=male&clothingColor=blue,sky',
                    'waiting_seed': 4
                },
                {
                    'username': 'dr_gulnoza_dermatolog',
                    'fname': 'Gulnoza',
                    'lname': 'Usmonova',
                    'gender': 'female',
                    'phone': '+998901110008',
                    'clinic': 'star-med-center',
                    'specialty_slug': 'dermatologiya-kosmetologiya',
                    'title': 'Shifokor Dermatovenerolog-Kosmetolog',
                    'room': '203-xona',
                    'exp': 9,
                    'fee': 150000,
                    'time': 15,
                    'prefix': 'D',
                    'rating': 4.8,
                    'bio': 'Allergik dermatitlar, toshmalar, akne davolash va terini dermatoskopik chuqur tahlil qilish.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_gulnoza_usmonova&gender=female&clothingColor=sky,teal',
                    'waiting_seed': 1
                },
                {
                    'username': 'dr_dilshod_endokrinolog',
                    'fname': 'Dilshod',
                    'lname': 'Normatov',
                    'gender': 'male',
                    'phone': '+998901110009',
                    'clinic': 'hayat-medical-center',
                    'specialty_slug': 'endokrinologiya',
                    'title': 'Oliy toifali Shifokor-Endokrinolog',
                    'room': '310-xona',
                    'exp': 13,
                    'fee': 170000,
                    'time': 15,
                    'prefix': 'E',
                    'rating': 4.9,
                    'bio': 'Qandli diabet, buqoq (qalqonsimon bez) kasalliklari, gormonlar tahlili va semizlikni kompleks davolash.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_dilshod_normatov&gender=male&clothingColor=teal,blue',
                    'waiting_seed': 2
                },
                {
                    'username': 'dr_shahnoza_gastro',
                    'fname': 'Shahnoza',
                    'lname': 'Mirzayeva',
                    'gender': 'female',
                    'phone': '+998901110010',
                    'clinic': 'shox-med-center',
                    'specialty_slug': 'gastroenterologiya',
                    'title': 'Shifokor Gastroenterolog-Gepatolog',
                    'room': '107-xona',
                    'exp': 12,
                    'fee': 165000,
                    'time': 15,
                    'prefix': 'M',
                    'rating': 4.9,
                    'bio': 'Gastrit, oshqozon yarasi, jigar yog\' bosishi va ichak mikroflorasini tiklash bo\'yicha ekspert.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_shahnoza_mirzayeva&gender=female&clothingColor=teal,sky',
                    'waiting_seed': 3
                },
                {
                    'username': 'dr_rustam_psixiatr',
                    'fname': 'Rustam',
                    'lname': 'Qodirov',
                    'gender': 'male',
                    'phone': '+998901110011',
                    'clinic': 'darmon-servis-med',
                    'specialty_slug': 'psixiatriya-psixologiya',
                    'title': 'Tibbiy Psixolog / Psixiatr',
                    'room': '220-xona',
                    'exp': 15,
                    'fee': 190000,
                    'time': 30,
                    'prefix': 'P',
                    'rating': 5.0,
                    'bio': 'Surunkali stress, panik ataka, vahima, tushkunlik va psixosomatik holatlarda professional yordam.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_rustam_qodirov&gender=male&clothingColor=blue,teal',
                    'waiting_seed': 1
                },
                {
                    'username': 'dr_zarina_onkolog',
                    'fname': 'Zarina',
                    'lname': 'Xoliqova',
                    'gender': 'female',
                    'phone': '+998901110012',
                    'clinic': 'akfa-medline',
                    'specialty_slug': 'onkologiya-mammologiya',
                    'title': 'Shifokor Onkolog-Mammolog',
                    'room': '502-xona',
                    'exp': 17,
                    'fee': 220000,
                    'time': 20,
                    'prefix': 'K',
                    'rating': 5.0,
                    'bio': 'Profilaktik onkoskrining, ko\'krak bezi tahlillari, xolsimon o\'smalar diagnostikasi va konsultatsiya.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_zarina_xoliqova&gender=female&clothingColor=pink,sky',
                    'waiting_seed': 2
                },
                {
                    'username': 'dr_bobur_pediatr',
                    'fname': 'Bobur',
                    'lname': 'Mahmudov',
                    'gender': 'male',
                    'phone': '+998901110013',
                    'clinic': 'medion-family-hospital',
                    'specialty_slug': 'pediatriya',
                    'title': 'Oliy toifali Bolalar Shifokori (Pediatr)',
                    'room': '103-xona',
                    'exp': 11,
                    'fee': 140000,
                    'time': 15,
                    'prefix': 'B',
                    'rating': 4.9,
                    'bio': 'Go\'daklar va bolalar parvarishi, immunitetni mustahkamlash, bolalar shamollashi va reabilitatsiya.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_bobur_mahmudov&gender=male&clothingColor=teal,sky',
                    'waiting_seed': 2
                },
                {
                    'username': 'dr_jasur_nevrolog',
                    'fname': 'Jasur',
                    'lname': 'Ismoilov',
                    'gender': 'male',
                    'phone': '+998901110014',
                    'clinic': 'city-med-tashkent',
                    'specialty_slug': 'nevrologiya',
                    'title': 'Nevropatolog / Vertebrolog',
                    'room': '304-xona',
                    'exp': 13,
                    'fee': 160000,
                    'time': 15,
                    'prefix': 'N',
                    'rating': 4.8,
                    'bio': 'Bosh miya qon aylanishi, nevritlar, osteoxondroz va asab tolalari siqilishi muammolari.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_jasur_ismoilov&gender=male&clothingColor=blue,sky',
                    'waiting_seed': 3
                },
                {
                    'username': 'dr_farida_kardiolog',
                    'fname': 'Farida',
                    'lname': 'To\'rayeva',
                    'gender': 'female',
                    'phone': '+998901110015',
                    'clinic': 'star-med-center',
                    'specialty_slug': 'kardiologiya',
                    'title': 'Kardiolog-Funksionalist / Oliy toifali',
                    'room': '206-xona',
                    'exp': 14,
                    'fee': 175000,
                    'time': 15,
                    'prefix': 'F',
                    'rating': 4.9,
                    'bio': 'Yurak ritmi buzilishlari, gipertoniya, stenokardiya va xolesterin nazorati bo\'yicha tajribali kardiolog.',
                    'photo_url': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_farida_turayeva&gender=female&clothingColor=teal,blue',
                    'waiting_seed': 2
                },
            ]

            # Reusable patient for queue tickets
            demo_patient, _ = User.objects.get_or_create(
                username='patient',
                defaults={'first_name': 'Anvar', 'last_name': 'Rahimov', 'role': 'patient'}
            )

            today = timezone.localdate()
            created_count = 0

            for d_info in doctors_dataset:
                user_obj, u_created = User.objects.get_or_create(
                    username=d_info['username'],
                    defaults={
                        'first_name': d_info['fname'],
                        'last_name': d_info['lname'],
                        'email': f"{d_info['username']}@medqueue.uz",
                        'role': 'doctor',
                        'gender': d_info['gender'],
                        'phone_number': d_info['phone'],
                        'must_change_password': False
                    }
                )
                if not u_created:
                    user_obj.gender = d_info['gender']
                    user_obj.first_name = d_info['fname']
                    user_obj.last_name = d_info['lname']
                    user_obj.save()
                else:
                    user_obj.set_password('pass1234')
                    user_obj.save()

                clinic_obj = clinics_map.get(d_info['clinic'])
                spec_obj = specialties_map.get(d_info['specialty_slug'])

                doc_obj, d_created = Doctor.objects.get_or_create(
                    user=user_obj,
                    defaults={
                        'clinic': clinic_obj,
                        'gender': d_info['gender'],
                        'title': d_info['title'],
                        'room_number': d_info['room'],
                        'experience_years': d_info['exp'],
                        'consultation_fee': d_info['fee'],
                        'avg_consultation_time': d_info['time'],
                        'rating': d_info['rating'],
                        'bio': d_info['bio'],
                        'photo_url': d_info['photo_url'],
                        'queue_prefix': d_info['prefix'],
                        'is_active_today': True,
                        'current_status': 'available',
                    }
                )
                if not d_created:
                    doc_obj.gender = d_info['gender']
                    doc_obj.photo_url = d_info['photo_url']
                    doc_obj.clinic = clinic_obj
                    doc_obj.save()

                if spec_obj:
                    doc_obj.specialties.add(spec_obj)

                # Seed realistic active queue tickets for today
                existing_tickets = QueueTicket.objects.filter(doctor=doc_obj, date=today).count()
                tickets_to_add = max(0, d_info['waiting_seed'] - existing_tickets)

                for t_idx in range(tickets_to_add):
                    appt = Appointment.objects.create(
                        patient=demo_patient,
                        doctor=doc_obj,
                        clinic=clinic_obj,
                        appointment_date=today,
                        appointment_time=datetime.time(9 + t_idx, 0),
                        status='checked_in',
                        chief_complaint=f"{spec_obj.name} bo'yicha profilaktik ko'rik"
                    )
                    ticket = QueueTicket.generate_next_ticket(doctor=doc_obj, appointment=appt)
                    ticket.status = 'waiting'
                    ticket.save()

                created_count += 1
                self.stdout.write(f"  + Dr. {d_info['fname']} {d_info['lname']} [{d_info['gender'].upper()}] ({spec_obj.name} • {clinic_obj.name})")

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {created_count} doctors with gender-accurate avatars across all specialties!"))
