from django.test import TestCase, Client
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from clinics.models import Clinic
from doctors.models import Doctor, Specialty
from appointments.models import Appointment, QueueTicket
from medical_records.models import AIConsultation, Review
from medical_records.ai_assistant import process_chat_message

class MedQueueRoleBasedAccessControlTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # 1. Patient User
        self.patient = User.objects.create_user(
            username='test_patient',
            password='testpassword123',
            first_name='Anvar',
            last_name='Rahimov',
            role='patient',
            phone_number='+998901112233'
        )

        # 2. Doctor User & Profile
        self.doctor_user = User.objects.create_user(
            username='test_doctor',
            password='testpassword123',
            first_name='Jamshid',
            last_name='Karimov',
            role='doctor',
            phone_number='+998909998877',
            must_change_password=False
        )

        self.clinic = Clinic.objects.create(
            name='Akfa Medline',
            slug='akfa-medline',
            district='Olmazor',
            phone='+998712033003',
            address='Olmazor t., 5A'
        )

        self.specialty_cardio = Specialty.objects.create(
            name='Kardiologiya',
            slug='kardiologiya'
        )

        self.specialty_neuro = Specialty.objects.create(
            name='Nevrologiya',
            slug='nevrologiya'
        )

        self.specialty_lor = Specialty.objects.create(
            name='LOR (Otorinolaringologiya)',
            slug='lor'
        )

        self.specialty_stomatology = Specialty.objects.create(
            name='Stomatologiya',
            slug='stomatologiya'
        )

        self.specialty_dermatology = Specialty.objects.create(
            name='Dermatologiya va Kosmetologiya',
            slug='dermatologiya'
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            clinic=self.clinic,
            room_number='204-xona',
            queue_prefix='A',
            avg_consultation_time=15
        )
        self.doctor.specialties.add(self.specialty_cardio)

        # 3. Admin User
        self.admin_user = User.objects.create_user(
            username='test_admin',
            password='testpassword123',
            first_name='Alisher',
            last_name='Usmonov',
            role='admin',
            is_staff=True,
            is_superuser=True
        )

    def test_public_registration_automatically_assigns_patient_role(self):
        """Verify that any user self-registering via the site automatically gets role='patient'."""
        response = self.client.post(reverse('accounts:register'), {
            'username': 'new_visitor',
            'first_name': 'Zafar',
            'last_name': 'Nazarov',
            'phone_number': '+998905554433',
            'gender': 'male',
            'password': 'safePassword123',
            'password_confirm': 'safePassword123',
        })
        self.assertEqual(response.status_code, 302)
        new_user = User.objects.get(username='new_visitor')
        self.assertEqual(new_user.role, 'patient')
        self.assertTrue(new_user.is_patient)
        self.assertFalse(new_user.is_doctor)
        self.assertFalse(new_user.is_admin_user)

    def test_patient_access_restriction_to_doctor_and_admin_dashboards(self):
        """Patient must NOT be able to access Doctor or Admin dashboards and gets redirected."""
        self.client.login(username='test_patient', password='testpassword123')

        # Attempt to access Doctor Dashboard
        doc_response = self.client.get(reverse('dashboard:doctor'))
        self.assertEqual(doc_response.status_code, 302)
        
        # Attempt to access Admin Dashboard
        admin_response = self.client.get(reverse('dashboard:admin'))
        self.assertEqual(admin_response.status_code, 302)

        # Attempt to access Admin Doctor Creation
        admin_doc_response = self.client.get(reverse('dashboard:admin_doctor_add'))
        self.assertEqual(admin_doc_response.status_code, 302)

        # Patient CAN access patient dashboard
        patient_response = self.client.get(reverse('dashboard:patient'))
        self.assertEqual(patient_response.status_code, 200)

    def test_admin_doctor_creation_with_auto_generated_credentials(self):
        """Admin creates a new doctor; username and secure password are generated and must_change_password is set."""
        self.client.login(username='test_admin', password='testpassword123')

        response = self.client.post(reverse('dashboard:admin_doctor_add'), {
            'first_name': 'Sardor',
            'last_name': 'Alimov',
            'phone_number': '+998901239988',
            'gender': 'male',
            'clinic': self.clinic.id,
            'specialties': [self.specialty_cardio.id],
            'title': 'Bosh Kardiolog',
            'room_number': '301-xona',
            'experience_years': 12,
            'consultation_fee': 180000,
            'avg_consultation_time': 20,
            'queue_prefix': 'S',
            'bio': 'Tajribali kardiolog',
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        
        # Verify doctor created in database
        sardor_user = User.objects.get(phone_number='+998901239988')
        self.assertEqual(sardor_user.role, 'doctor')
        self.assertFalse(sardor_user.is_staff)
        self.assertTrue(sardor_user.must_change_password)
        self.assertTrue(sardor_user.username.startswith('dr_sardor_alimov'))
        
        sardor_doc = Doctor.objects.get(user=sardor_user)
        self.assertEqual(sardor_doc.room_number, '301-xona')

        # Verify newly created doctor credentials session banner is shown on admin page
        self.assertContains(response, "Bir Martalik Kirish Ma'lumotlari")
        self.assertContains(response, sardor_user.username)

    def test_mandatory_password_change_flow_for_new_doctor(self):
        """Doctor with must_change_password=True is forced to change password before accessing dashboard."""
        # 1. Create a doctor with temporary password and must_change_password=True
        temp_doc_user = User.objects.create_user(
            username='dr_temporary',
            password='TempSecretPassword123!',
            first_name='Nodir',
            last_name='Toshmatov',
            role='doctor',
            phone_number='+998904443322',
            must_change_password=True
        )
        Doctor.objects.create(
            user=temp_doc_user,
            clinic=self.clinic,
            room_number='102-xona',
            queue_prefix='N'
        )

        # 2. Login as this doctor
        login_success = self.client.login(username='dr_temporary', password='TempSecretPassword123!')
        self.assertTrue(login_success)

        # 3. Attempt to access doctor dashboard -> redirected to change-password
        dash_response = self.client.get(reverse('dashboard:doctor'))
        self.assertEqual(dash_response.status_code, 302)
        self.assertIn(reverse('accounts:change_password'), dash_response.url)

        # 4. Access change password page -> 200 OK
        cp_page = self.client.get(reverse('accounts:change_password'))
        self.assertEqual(cp_page.status_code, 200)

        # 5. Submit new personal password
        cp_submit = self.client.post(reverse('accounts:change_password'), {
            'new_password': 'MyNewPermanentPassword123!',
            'confirm_password': 'MyNewPermanentPassword123!'
        })
        self.assertEqual(cp_submit.status_code, 302)

        # 6. Verify must_change_password is now False and new password is set
        temp_doc_user.refresh_from_db()
        self.assertFalse(temp_doc_user.must_change_password)
        self.assertTrue(temp_doc_user.check_password('MyNewPermanentPassword123!'))

        # 7. Now doctor can access doctor dashboard freely
        new_dash_response = self.client.get(reverse('dashboard:doctor'))
        self.assertEqual(new_dash_response.status_code, 200)

    def test_api_permission_doctor_next_patient(self):
        """Patient cannot call Doctor Next Patient API endpoint."""
        today = timezone.localdate()
        appt = Appointment.objects.create(patient=self.patient, doctor=self.doctor, clinic=self.clinic, appointment_date=today)
        t = QueueTicket.generate_next_ticket(doctor=self.doctor, appointment=appt)

        # 1. Patient attempt -> 403 Forbidden
        self.client.login(username='test_patient', password='testpassword123')
        forbidden_response = self.client.post(
            reverse('api:doctor_next_patient'),
            data={'doctor_id': self.doctor.id},
            content_type='application/json'
        )
        self.assertEqual(forbidden_response.status_code, 403)

        # 2. Doctor attempt -> 200 OK
        self.client.login(username='test_doctor', password='testpassword123')
        ok_response = self.client.post(
            reverse('api:doctor_next_patient'),
            data={'doctor_id': self.doctor.id},
            content_type='application/json'
        )
        self.assertEqual(ok_response.status_code, 200)
        self.assertTrue(ok_response.json()['success'])

    def test_clinic_detail_and_add_review(self):
        """Verify clinic detail renders cleanly without NoReverseMatch and allows submitting a review."""
        # 1. Anonymous visitor can view clinic detail
        response = self.client.get(reverse('clinics:detail', kwargs={'slug': self.clinic.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.clinic.name)

        # 2. Authenticated patient submits a review
        self.client.login(username='test_patient', password='testpassword123')
        post_response = self.client.post(reverse('clinics:add_review', kwargs={'clinic_slug': self.clinic.slug}), {
            'rating': 5,
            'comment': 'Juda ajoyib xizmat ko\'rsatildi, navbat tez o\'tdi!'
        })
        self.assertEqual(post_response.status_code, 302)

        # 3. Check review saved in database
        review = Review.objects.filter(clinic=self.clinic, patient=self.patient).first()
        self.assertIsNotNone(review)
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.comment, "Juda ajoyib xizmat ko'rsatildi, navbat tez o'tdi!")

    def test_seed_doctors_command_creates_multi_specialty_doctors(self):
        """Verify that seed_doctors management command creates 15+ doctors across all requested specialties."""
        call_command('seed_doctors')
        
        # Check doctors exist across multiple specialties
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Stomatologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Terapevt').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Urologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Ginekologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Oftalmologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='LOR').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Ortopediya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Dermatologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Endokrinologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Gastroenterologiya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Psixiatriya').exists())
        self.assertTrue(Doctor.objects.filter(specialties__name__icontains='Onkologiya').exists())
        
        # Total doctors count should be >= 15
        self.assertGreaterEqual(Doctor.objects.count(), 15)

        # Check gender and avatar assignments
        zarina = Doctor.objects.get(user__username='dr_zarina_onkolog')
        self.assertEqual(zarina.gender, 'female')
        self.assertIn('gender=female', zarina.avatar_url)

        sardor = Doctor.objects.get(user__username='dr_sardor_terapevt')
        self.assertEqual(sardor.gender, 'male')
        self.assertIn('gender=male', sardor.avatar_url)

    def test_ai_assistant_routes_dental_symptoms_to_stomatolog(self):
        """Verify AI assistant routes 'Tishim 2 kundan beri og'riyapti' to Stomatologiya."""
        call_command('seed_doctors')
        res = process_chat_message("Tishim 2 kundan beri qattiq og'riyapti, ovqat yeyolmayapman", chat_history=[])
        self.assertEqual(res['ehtimoliy_soha'], "Stomatologiya")
        self.assertTrue(res['is_ready_for_recommendation'])
        self.assertTrue(any("Stomatolog" in d['primary_specialty'] or "Stomatologiya" in d['primary_specialty'] for d in res['matched_doctors']))

    def test_ai_assistant_routes_dermatology_symptoms_to_dermatolog(self):
        """Verify AI assistant routes 'Terimda qichishuvchi toshmalar bor' to Dermatologiya."""
        call_command('seed_doctors')
        res = process_chat_message("Terimda 3 kundan beri qizil qichishuvchi toshma va dog'lar paydo bo'ldi", chat_history=[])
        self.assertEqual(res['ehtimoliy_soha'], "Dermatologiya")
        self.assertTrue(res['is_ready_for_recommendation'])

    def test_conversational_ai_general_chat_greetings(self):
        """Test: 'Salom, qalaysan?' returns natural greeting without starting medical triage or doctor cards."""
        res = process_chat_message("Salom, qalaysan?", chat_history=[])
        self.assertEqual(res['mode'], "general_chat")
        self.assertFalse(res['is_ready_for_recommendation'])
        self.assertIn("yaxshiman", res['message'].lower())
        self.assertEqual(len(res['matched_doctors']), 0)

    def test_conversational_ai_transition_from_chit_chat_to_triage(self):
        """Casual chat then user mentions 'Tomog'im og'riyapti' -> smoothly transitions to LOR medical triage."""
        history = [
            {'role': 'user', 'content': "Salom, qalaysan?"},
            {'role': 'assistant', 'content': "Salom! Yaxshiman, rahmat. O'zingiz qandaysiz?"},
            {'role': 'user', 'content': "Biroz gaplashsak bo'ladimi?"},
            {'role': 'assistant', 'content': "Albatta, bemalol suhbatlashishimiz mumkin! Sizni nima o'ylantiryapti?"},
        ]
        
        # User mentions symptom
        res = process_chat_message("Tomog'im og'riyapti", chat_history=history)
        self.assertEqual(res['mode'], "medical_triage")
        self.assertTrue("tomo" in res['message'].lower() or "lor" in res['message'].lower())

    def test_conversational_ai_multi_turn_flow(self):
        """Verify conversational multi-turn flow: asks clarifying question on turn 1, gives recommendations on turn 2."""
        # Turn 1: Brief symptom
        res1 = process_chat_message("Boshim og'riyapti", chat_history=[])
        self.assertFalse(res1['is_ready_for_recommendation'])
        self.assertIn("qachondan", res1['message'].lower())
        self.assertTrue(len(res1['quick_replies']) > 0)

        # Turn 2: Follow-up response
        history = [
            {'role': 'user', 'content': "Boshim og'riyapti"},
            {'role': 'assistant', 'content': res1['message']}
        ]
        res2 = process_chat_message("2 kundan beri og'riyapti, ensamda simillovchi og'riq bor", chat_history=history)
        self.assertTrue(res2['is_ready_for_recommendation'])
        self.assertEqual(res2['ehtimoliy_soha'], "Nevrologiya")
        self.assertFalse(res2['is_emergency'])

        # Check API endpoint
        self.client.login(username='test_patient', password='testpassword123')
        api_response = self.client.post(
            reverse('api:ai_chat'),
            data={'message': "2 kundan beri boshim og'riyapti", 'history': history},
            content_type='application/json'
        )
        self.assertEqual(api_response.status_code, 200)
        self.assertTrue(api_response.json()['success'])

    def test_conversational_ai_medication_refusal(self):
        """Verify that AI politely declines when user asks for specific medicine and redirects to doctor."""
        res = process_chat_message("Menga qanaqa dori ichishni ayt, paracetamol ichaymi?", chat_history=[])
        self.assertIn("haqqim yo'q", res['message'].lower() + res['umumiy_tavsiya'].lower())
        self.assertNotIn("paracetamol iching", res['message'].lower())

    def test_conversational_ai_emergency_detection(self):
        """Verify AI detects emergency symptoms and immediately suggests calling 103."""
        res = process_chat_message("Ko'kragim qisilyapti, nafasim qisilib hushimni yo'qotyapman", chat_history=[])
        self.assertTrue(res['is_emergency'])
        self.assertEqual(res['shoshilinchlik'], "yuqori")
        self.assertIn("103", res['message'])

    def test_telegram_bot_user_linking_enforces_patient_role(self):
        """Verify Telegram bot user linking strictly creates role='patient' users."""
        from accounts.telegram_bot import MedQueueTelegramBot
        
        # Unlinked user
        self.assertIsNone(MedQueueTelegramBot.get_user_by_telegram_id("987654321"))
        
        # Link an existing user
        self.patient.telegram_id = "987654321"
        self.patient.save()
        
        found = MedQueueTelegramBot.get_user_by_telegram_id("987654321")
        self.assertIsNotNone(found)
        self.assertEqual(found.username, self.patient.username)
        self.assertEqual(found.role, 'patient')
        self.assertFalse(found.is_staff)

    def test_telegram_bot_queue_booking_and_signal_dispatch(self):
        """Verify Telegram queue booking generates ticket and dispatches signals safely."""
        call_command('seed_doctors')
        doctor = Doctor.objects.first()
        today = timezone.localdate()
        
        appt = Appointment.objects.create(
            patient=self.patient,
            doctor=doctor,
            clinic=doctor.clinic,
            appointment_date=today,
            status='in_queue',
            chief_complaint="Telegram bot test booking"
        )
        ticket = QueueTicket.generate_next_ticket(doctor=doctor, appointment=appt)
        
        self.assertIsNotNone(ticket)
        self.assertEqual(ticket.doctor, doctor)
        self.assertEqual(ticket.appointment.patient, self.patient)
        self.assertTrue(ticket.ticket_code.startswith(doctor.queue_prefix))
        
        # Calling the ticket triggers signal safely
        ticket.status = 'called'
        ticket.save()
        self.assertEqual(ticket.status, 'called')


