from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify
from django.db import transaction
from accounts.models import User
from clinics.models import Clinic, Department
from doctors.models import Doctor, Specialty, DoctorSchedule
from appointments.models import Appointment, QueueTicket, QueueLog
from medical_records.models import MedicalRecord, Prescription, LabResult, Review
import datetime

class Command(BaseCommand):
    help = "Populate database with realistic Tashkent healthcare demo data and active queues."

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Seeding MedQueue Tashkent demo data..."))

        with transaction.atomic():
            # 1. Superuser / Admin
            admin_user, _ = User.objects.get_or_create(
                username='admin',
                defaults={
                    'email': 'admin@medqueue.uz',
                    'first_name': 'Alisher',
                    'last_name': 'Usmonov',
                    'role': 'admin',
                    'is_staff': True,
                    'is_superuser': True,
                    'phone_number': '+998900000001',
                    'address': 'Toshkent sh., Mirobod t.',
                }
            )
            admin_user.set_password('pass1234')
            admin_user.save()

            # 2. Main Demo Patient (Anvar Rahimov)
            patient_user, _ = User.objects.get_or_create(
                username='patient',
                defaults={
                    'email': 'patient@medqueue.uz',
                    'first_name': 'Anvar',
                    'last_name': 'Rahimov',
                    'role': 'patient',
                    'phone_number': '+998901234567',
                    'gender': 'male',
                    'blood_group': 'O+',
                    'birth_date': datetime.date(1994, 6, 15),
                    'address': 'Toshkent sh., Chilonzor tumani, 9-mavze',
                    'allergies': 'Penitsillinga yuqori sezuvchanlik',
                    'chronic_diseases': 'Boshlang\'ich arterial gipertoniya',
                    'emergency_contact_name': 'Zilola Rahimova (Turmush o\'rtog\'i)',
                    'emergency_contact_phone': '+998909876543',
                }
            )
            patient_user.set_password('pass1234')
            patient_user.save()

            # Extra Patients for Queue
            patients_data = [
                ('dilshod', 'Dilshod', 'Saidov', '+998901112233', 'male', 'A+'),
                ('malika', 'Malika', 'Karimova', '+998902223344', 'female', 'B+'),
                ('jasur', 'Jasur', 'Qodirov', '+998903334455', 'male', 'AB+'),
                ('shahnoza', 'Shahnoza', 'Akbarova', '+998904445566', 'female', 'O-'),
                ('bekzod', 'Bekzod', 'Mahmudov', '+998905556677', 'male', 'A-'),
            ]
            patient_objs = []
            for uname, fname, lname, phone, gender, bg in patients_data:
                p_u, _ = User.objects.get_or_create(
                    username=uname,
                    defaults={
                        'first_name': fname,
                        'last_name': lname,
                        'role': 'patient',
                        'phone_number': phone,
                        'gender': gender,
                        'blood_group': bg,
                        'email': f"{uname}@mail.uz"
                    }
                )
                p_u.set_password('pass1234')
                p_u.save()
                patient_objs.append(p_u)

            # 3. Specialties
            specs_data = [
                ('Kardiologiya', 'kardiologiya', 'bi-heart-pulse-fill', 'Yurak-qon tomir kasalliklari diagnostikasi va davolash'),
                ('Pediatriya', 'pediatriya', 'bi-emoji-smile-fill', 'Bolalar kasalliklari va profilaktik ko\'rik'),
                ('Nevrologiya', 'nevrologiya', 'bi-activity', 'Asab tizimi kasalliklari va insult profilaktikasi'),
                ('Terapiya', 'terapiya', 'bi-capsule', 'Umumiy amaliyot va ichki kasalliklar'),
                ('Travmatologiya va Ortopediya', 'travmatologiya-ortopediya', 'bi-bandaid-fill', 'Suyak, bo\'g\'im va jarohatlarni davolash'),
                ('Endokrinologiya', 'endokrinologiya', 'bi-droplet-fill', 'Qalqonsimon bez va moddalar almashinuvi'),
                ('Oftalmologiya', 'oftalmologiya', 'bi-eye-fill', 'Ko\'z kasalliklari va ko\'rish qobiliyatini tekshirish'),
                ('Stomatologiya', 'stomatologiya', 'bi-shield-plus', 'Tish davolash va estetik stomatologiya'),
            ]
            specialties = {}
            for name, slug_val, icon, desc in specs_data:
                spec, _ = Specialty.objects.get_or_create(
                    name=name,
                    defaults={'slug': slug_val, 'icon': icon, 'description': desc}
                )
                specialties[name] = spec

            # 4. Tashkent Clinics
            clinics_data = [
                {
                    'name': 'Akfa Medline',
                    'slug': 'akfa-medline',
                    'tagline': 'O\'rta Osiyodagi eng yirik zamonaviy xususiy tibbiyot markazi',
                    'description': 'Akfa Medline — zamonaviy diagnostika va jarrohlik markazi. Yuqori aniqlikdagi MRT, MSKT, laboratoriya va malakali xorijiy mutaxassislar.',
                    'address': 'Toshkent sh., Olmazor t., Kichik halqa yo\'li, 5A',
                    'district': 'Olmazor',
                    'phone': '+998 (71) 203-30-03',
                    'rating': 4.9,
                    'reviews_count': 142,
                    'is_24_7': True,
                    'image_url': 'https://images.unsplash.com/photo-1586773860418-d37222d8fce3?auto=format&fit=crop&w=800&q=80',
                    'departments': ['Kardiologiya', 'Nevrologiya', 'Jarrohlik', 'Diagnostika va MRT', 'Pediatriya'],
                },
                {
                    'name': 'Shox Med Center',
                    'slug': 'shox-med-center',
                    'tagline': 'Ko\'p tarmoqli innovatsion tibbiyot va reabilitatsiya markazi',
                    'description': 'Shox Med Center — jahon andozalariga mos keluvchi ko\'p tarmoqli klinika. Kardiologiya, pediatriya va ambulator davolash.',
                    'address': 'Toshkent sh., Mirobod t., Nukus ko\'chasi, 29',
                    'district': 'Mirobod',
                    'phone': '+998 (71) 202-02-02',
                    'rating': 4.8,
                    'reviews_count': 98,
                    'is_24_7': True,
                    'image_url': 'https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?auto=format&fit=crop&w=800&q=80',
                    'departments': ['Pediatriya', 'Terapiya', 'Nevrologiya', 'Kardiologiya'],
                },
                {
                    'name': 'Hayat Medical Center',
                    'slug': 'hayat-medical-center',
                    'tagline': 'Siz va oilangiz salomatligi uchun ishonchli markaz',
                    'description': 'Hayat Medical Center — Yunusobod tumanida joylashgan premium tibbiyot majmuasi. 24/7 qabulxona va tezkor tahlillar.',
                    'address': 'Toshkent sh., Yunusobod t., Amir Temur shox ko\'chasi, 45',
                    'district': 'Yunusobod',
                    'phone': '+998 (71) 200-88-00',
                    'rating': 4.9,
                    'reviews_count': 115,
                    'is_24_7': False,
                    'image_url': 'https://images.unsplash.com/photo-1516549655169-df83a0774514?auto=format&fit=crop&w=800&q=80',
                    'departments': ['Kardiologiya', 'Nevrologiya', 'Terapiya', 'Endokrinologiya'],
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
                    'reviews_count': 84,
                    'is_24_7': True,
                    'image_url': 'https://images.unsplash.com/photo-1538108149393-fbbd81895907?auto=format&fit=crop&w=800&q=80',
                    'departments': ['Terapiya', 'Oftalmologiya', 'Pediatriya'],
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
                    'reviews_count': 62,
                    'is_24_7': False,
                    'image_url': 'https://images.unsplash.com/photo-1629909613654-28e377c37b09?auto=format&fit=crop&w=800&q=80',
                    'departments': ['Terapiya', 'Kardiologiya', 'Stomatologiya'],
                },
            ]

            clinics = {}
            for c_data in clinics_data:
                depts = c_data.pop('departments')
                clinic, _ = Clinic.objects.get_or_create(
                    slug=c_data['slug'],
                    defaults=c_data
                )
                clinics[clinic.slug] = clinic
                for d_name in depts:
                    Department.objects.get_or_create(
                        clinic=clinic,
                        name=d_name,
                        defaults={'floor': '2-qavat', 'icon': 'bi-heart-pulse'}
                    )

            # 5. Tashkent Doctors
            doctors_data = [
                {
                    'username': 'doctor', # Flagship demo doctor
                    'email': 'doctor@medqueue.uz',
                    'fname': 'Jamshid',
                    'lname': 'Karimov',
                    'gender': 'male',
                    'phone': '+998901234501',
                    'clinic_slug': 'akfa-medline',
                    'specialty': 'Kardiologiya',
                    'title': 'Oliy toifali shifokor-kardiolog, Tibbiyot fanlari nomzodi',
                    'room': '204-xona',
                    'exp': 14,
                    'fee': 180000,
                    'avg_time': 12,
                    'prefix': 'A',
                    'photo': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_jamshid_karimov&gender=male&clothingColor=blue,sky',
                    'bio': 'Akfa Medline klinikasining yetakchi kardiologi. 14 yillik amaliy tajriba, Germaniya va Rossiyada malaka oshirgan. EKG, Exokardiografiya va gipertoniya davolash bo\'yicha mutaxassis.',
                    'education': 'Toshkent Tibbiyot Akademiyasi (2010), Berlin Charité Hospital amaliyoti (2018).',
                },
                {
                    'username': 'dr_nilufar',
                    'email': 'nilufar@medqueue.uz',
                    'fname': 'Nilufar',
                    'lname': 'Rustamova',
                    'gender': 'female',
                    'phone': '+998901234502',
                    'clinic_slug': 'shox-med-center',
                    'specialty': 'Pediatriya',
                    'title': 'Bosh pediatr, Oliy toifali shifokor',
                    'room': '108-xona',
                    'exp': 11,
                    'fee': 140000,
                    'avg_time': 15,
                    'prefix': 'P',
                    'photo': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_nilufar_rustamova&gender=female&clothingColor=teal,sky',
                    'bio': 'Bolalar salomatligi, immunitetni mustahkamlash va bolalar yuqumli kasalliklari profilaktikasi bo\'yicha mutaxassis.',
                    'education': 'Toshkent Pediatriya Tibbiyot Instituti (SAMPI, 2013).',
                },
                {
                    'username': 'dr_sardor',
                    'email': 'sardor@medqueue.uz',
                    'fname': 'Sardor',
                    'lname': 'Alimov',
                    'gender': 'male',
                    'phone': '+998901234503',
                    'clinic_slug': 'hayat-medical-center',
                    'specialty': 'Nevrologiya',
                    'title': 'Katta nevrolog, Vertebrolog',
                    'room': '312-xona',
                    'exp': 9,
                    'fee': 160000,
                    'avg_time': 15,
                    'prefix': 'N',
                    'photo': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_sardor_alimov&gender=male&clothingColor=sky,blue',
                    'bio': 'Umurtqa pog\'onasi churralari, surunkali bosh og\'riqlari va asab tizimi faoliyatini tiklash.',
                    'education': 'Toshkent Tibbiyot Akademiyasi (2015).',
                },
                {
                    'username': 'dr_gulnoza',
                    'email': 'gulnoza@medqueue.uz',
                    'fname': 'Gulnoza',
                    'lname': 'Xoliqova',
                    'gender': 'female',
                    'phone': '+998901234504',
                    'clinic_slug': 'medion-family-hospital',
                    'specialty': 'Terapiya',
                    'title': 'Oliy toifali terapevt-gastroenterolog',
                    'room': '102-xona',
                    'exp': 12,
                    'fee': 130000,
                    'avg_time': 15,
                    'prefix': 'T',
                    'photo': 'https://api.dicebear.com/7.x/personas/svg?seed=dr_gulnoza_xoliqova&gender=female&clothingColor=pink,sky',
                    'bio': 'Oshqozon-ichak trakti, jigar va o\'t pufagi kasalliklarini kompleks davolash.',
                    'education': 'Samarqand Davlat Tibbiyot Universiteti (2012).',
                },
            ]

            created_doctors = []
            for d_info in doctors_data:
                d_user, _ = User.objects.get_or_create(
                    username=d_info['username'],
                    defaults={
                        'email': d_info['email'],
                        'first_name': d_info['fname'],
                        'last_name': d_info['lname'],
                        'role': 'doctor',
                        'phone_number': d_info['phone'],
                        'gender': d_info['gender'],
                    }
                )
                d_user.gender = d_info['gender']
                d_user.set_password('pass1234')
                d_user.save()

                clinic_obj = clinics[d_info['clinic_slug']]
                dept_obj = Department.objects.filter(clinic=clinic_obj, name__icontains=d_info['specialty'][:5]).first()

                doctor_obj, _ = Doctor.objects.get_or_create(
                    user=d_user,
                    defaults={
                        'clinic': clinic_obj,
                        'department': dept_obj,
                        'gender': d_info['gender'],
                        'title': d_info['title'],
                        'room_number': d_info['room'],
                        'experience_years': d_info['exp'],
                        'consultation_fee': d_info['fee'],
                        'avg_consultation_time': d_info['avg_time'],
                        'queue_prefix': d_info['prefix'],
                        'photo_url': d_info['photo'],
                        'bio': d_info['bio'],
                        'education': d_info['education'],
                        'rating': 4.9,
                        'is_active_today': True,
                        'current_status': 'available',
                    }
                )
                doctor_obj.specialties.add(specialties[d_info['specialty']])

                # Schedules (Mon-Sat)
                for day in range(6):
                    DoctorSchedule.objects.get_or_create(
                        doctor=doctor_obj,
                        day_of_week=day,
                        defaults={'start_time': '09:00', 'end_time': '17:00'}
                    )
                created_doctors.append(doctor_obj)

            lead_doctor = created_doctors[0] # Dr. Jamshid Karimov

            # 6. ACTIVE LIVE QUEUES FOR TODAY (THE CORE DEMO ENGINE)
            today = timezone.localdate()
            now = timezone.now()

            # Clear old tickets for today if any to guarantee crisp test state
            QueueTicket.objects.filter(doctor=lead_doctor, date=today).delete()
            Appointment.objects.filter(doctor=lead_doctor, appointment_date=today).delete()

            # Create tickets A-021, A-022, A-023, A-024 (Anvar!), A-025, A-026
            queue_sequence = [
                (21, patient_objs[0], 'called', 'Yurak ritmi buzilishi, taxikardiya'), # Dilshod (Current!)
                (22, patient_objs[1], 'waiting', 'Ko\'krak qafasida og\'irlik'), # Malika (1 ahead)
                (23, patient_objs[2], 'waiting', 'Qon bosimi ko\'tarilishi 150/95'), # Jasur (2 ahead)
                (24, patient_user, 'waiting', 'Rejali kardiologik ko\'rik va EKG xulosasi'), # Anvar (Ticket A-024!)
                (25, patient_objs[3], 'waiting', 'Charchoq va nafas qisishi'), # Shahnoza
                (26, patient_objs[4], 'waiting', 'Yurak sohasida sanchiq'), # Bekzod
            ]

            for num, p_obj, status_val, complaint in queue_sequence:
                appt = Appointment.objects.create(
                    patient=p_obj,
                    doctor=lead_doctor,
                    clinic=lead_doctor.clinic,
                    appointment_date=today,
                    appointment_type='online_queue',
                    status='called' if status_val == 'called' else 'in_queue',
                    chief_complaint=complaint
                )
                t_code = f"A-{num:03d}"
                ticket = QueueTicket.objects.create(
                    appointment=appt,
                    doctor=lead_doctor,
                    date=today,
                    ticket_number=num,
                    ticket_code=t_code,
                    status=status_val,
                    priority='normal',
                    called_at=now - datetime.timedelta(minutes=5) if status_val == 'called' else None,
                    started_at=now - datetime.timedelta(minutes=5) if status_val == 'called' else None,
                )
                QueueLog.objects.create(
                    ticket=ticket,
                    action='created',
                    message=f"Talon {t_code} yaratildi va navbatga qo'yildi."
                )

            # 7. Medical History & Lab Results for Anvar Rahimov
            med_rec = MedicalRecord.objects.create(
                patient=patient_user,
                doctor=lead_doctor,
                diagnosis='Arterial gipertoniya I bosqich, xavf 2',
                icd_code='I10',
                symptoms='Bosh aylanishi, orqa ensa sohasida og\'irlik, ish vaqtida qon bosimi 140/90 gacha ko\'tarilishi.',
                objective_examination='Yurak tonlari aniq, ritmik. Puls 76 zarba/daq. Arterial qon bosimi 135/85 mm sim. ust.',
                treatment_plan='Tuz iste\'molini cheklash (kuniga <5g), jismoniy faollikni oshirish (kuniga 30 daqiqa piyoda yurish), dori vositalarini doimiy qabul qilish.',
                doctor_notes='1 oydan so\'ng qon bosimi kundaligi bilan qayta ko\'rikka kelish tavsiya etildi.',
                blood_pressure='135/85',
                heart_rate=76,
                temperature=36.6,
                weight=78.5,
                follow_up_date=today + datetime.timedelta(days=30)
            )

            Prescription.objects.create(
                record=med_rec,
                medication_name='Kardiomagnil 75mg',
                dosage='1 tabletkadan kuniga 1 mahal kechki ovqatdan so\'ng',
                duration='30 kun',
                instructions='Suv bilan butunlay yutish'
            )
            Prescription.objects.create(
                record=med_rec,
                medication_name='Enalapril 5mg',
                dosage='1 tabletkadan ertalab och qoringa',
                duration='30 kun',
                instructions='Har kuni bir xil vaqtda ichish'
            )
            Prescription.objects.create(
                record=med_rec,
                medication_name='Magnelis B6',
                dosage='1 tabletkadan 2 mahal',
                duration='20 kun',
                instructions='Ovqat vaqtida'
            )

            # Lab Results for Anvar
            LabResult.objects.create(
                patient=patient_user,
                doctor=lead_doctor,
                clinic=lead_doctor.clinic,
                test_name='Klinik Umumiy Qon Tahlili (UQT)',
                category='Gematologiya',
                status='ready',
                result_summary='Ko\'rsatkichlar me\'yor chegarasida. Leykotsitoz yoki anemiya belgilari aniqlanmadi.',
                parameters=[
                    {'name': 'Gemoglobin (Hb)', 'value': '146 g/l', 'normal': '130 - 160 g/l', 'status': 'normal'},
                    {'name': 'Eritrotsitlar (RBC)', 'value': '4.75 x10^12/l', 'normal': '4.0 - 5.0 x10^12/l', 'status': 'normal'},
                    {'name': 'Leykotsitlar (WBC)', 'value': '6.8 x10^9/l', 'normal': '4.0 - 9.0 x10^9/l', 'status': 'normal'},
                    {'name': 'Trombotsitlar (PLT)', 'value': '240 x10^9/l', 'normal': '180 - 320 x10^9/l', 'status': 'normal'},
                    {'name': 'EChT (ESR)', 'value': '6 mm/soat', 'normal': '2 - 10 mm/soat', 'status': 'normal'},
                ],
                lab_technician='Dr. Dilnoza Karimova',
                test_date=today - datetime.timedelta(days=2)
            )

            LabResult.objects.create(
                patient=patient_user,
                doctor=lead_doctor,
                clinic=lead_doctor.clinic,
                test_name='Biokimyoviy Qon Tahlili (Lipid spektri & Glyukoza)',
                category='Biokimyo',
                status='ready',
                result_summary='Umumiy xolesterin miqdori biroz yuqori. Glyukoza va jigar fermentlari me\'yorda.',
                parameters=[
                    {'name': 'Qon glyukozasi', 'value': '5.2 mmol/l', 'normal': '3.3 - 5.5 mmol/l', 'status': 'normal'},
                    {'name': 'Umumiy xolesterin', 'value': '5.8 mmol/l', 'normal': '3.0 - 5.2 mmol/l', 'status': 'high'},
                    {'name': 'Triglitseridlar', 'value': '1.6 mmol/l', 'normal': '< 1.7 mmol/l', 'status': 'normal'},
                    {'name': 'Kreatinin', 'value': '82 mkmol/l', 'normal': '62 - 106 mkmol/l', 'status': 'normal'},
                    {'name': 'ALT (Alaninaminotransferaza)', 'value': '24 U/l', 'normal': '< 41 U/l', 'status': 'normal'},
                ],
                lab_technician='Dr. Dilnoza Karimova',
                test_date=today - datetime.timedelta(days=2)
            )

            # Reviews
            Review.objects.create(
                patient=patient_user,
                clinic=lead_doctor.clinic,
                doctor=lead_doctor,
                rating=5,
                comment="MedQueue tizimi orqali Akfa Medline ga navbat oldim. 1 daqiqa ham navbatda turmadim, smartfondan navbatni kuzatib o'z vaqtida kirdim. Dr. Jamshid juda bilimli va e'tiborli shifokor!"
            )

        self.stdout.write(self.style.SUCCESS("Demo data successfully populated!"))
        self.stdout.write(self.style.SUCCESS("Demo Accounts Ready:"))
        self.stdout.write(self.style.SUCCESS("1. Patient: patient@medqueue.uz / pass1234 (Anvar Rahimov - Ticket A-024)"))
        self.stdout.write(self.style.SUCCESS("2. Doctor:  doctor@medqueue.uz / pass1234 (Dr. Jamshid Karimov - Akfa Medline)"))
        self.stdout.write(self.style.SUCCESS("3. Admin:   admin@medqueue.uz / pass1234"))
