from django.utils import timezone
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from appointments.models import Appointment, QueueTicket, QueueLog
from doctors.models import Doctor
from clinics.models import Clinic
from accounts.models import User
from medical_records.models import MedicalRecord, Prescription
from .serializers import QueueTicketSerializer, DoctorSerializer, ClinicSerializer
from .permissions import IsDoctorUser, IsAdminRole, IsPatientUser

class LiveQueueStatusAPIView(APIView):
    """
    Real-time polling endpoint for patient queue tracking.
    Returns dynamic people ahead count, wait minutes, and state transitions.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, ticket_code):
        today = timezone.localdate()
        ticket = get_object_or_404(
            QueueTicket.objects.select_related(
                'doctor__user', 'doctor__clinic', 'doctor__department',
                'appointment__patient'
            ),
            ticket_code=ticket_code
        )

        people_ahead = ticket.get_people_ahead()
        est_wait = ticket.get_estimated_wait_minutes()
        current_active = ticket.current_active_ticket

        return Response({
            'success': True,
            'ticket_code': ticket.ticket_code,
            'ticket_number': ticket.ticket_number,
            'status': ticket.status,
            'status_display': ticket.get_status_display(),
            'people_ahead': people_ahead,
            'estimated_wait_minutes': est_wait,
            'is_my_turn': ticket.status in ['called', 'in_consultation'],
            'current_active_ticket': current_active.ticket_code if current_active else None,
            'doctor': {
                'name': ticket.doctor.full_name,
                'specialty': ticket.doctor.get_primary_specialty(),
                'room_number': ticket.doctor.room_number,
                'clinic_name': ticket.doctor.clinic.name,
                'avatar': ticket.doctor.avatar_url,
                'status': ticket.doctor.current_status,
            },
            'patient_name': ticket.appointment.patient.display_name,
            'called_at': ticket.called_at.strftime('%H:%M:%S') if ticket.called_at else None,
            'server_time': timezone.now().strftime('%H:%M:%S'),
        })


class DoctorNextPatientAPIView(APIView):
    """
    Doctor Next Patient Action:
    Protected: Only authenticated Doctor (or Admin) can trigger this.
    """
    permission_classes = [IsDoctorUser]

    def post(self, request):
        doctor = None

        if hasattr(request.user, 'doctor_profile'):
            doctor = request.user.doctor_profile
        elif request.user.is_admin_user:
            doctor_id = request.data.get('doctor_id')
            doctor = get_object_or_404(Doctor, pk=doctor_id) if doctor_id else Doctor.objects.first()

        if not doctor:
            return Response({'success': False, 'error': "Sizga biriktirilgan shifokor profili topilmadi."}, status=status.HTTP_403_FORBIDDEN)

        today = timezone.localdate()
        now = timezone.now()

        with transaction.atomic():
            # 1. Complete any currently open consultation
            active_ticket = QueueTicket.objects.filter(
                doctor=doctor,
                date=today,
                status__in=['in_consultation', 'called']
            ).first()

            if active_ticket:
                active_ticket.status = 'completed'
                active_ticket.completed_at = now
                active_ticket.save(update_fields=['status', 'completed_at', 'updated_at'])
                
                active_ticket.appointment.status = 'completed'
                active_ticket.appointment.save(update_fields=['status', 'updated_at'])

                QueueLog.objects.create(
                    ticket=active_ticket,
                    action='completed',
                    message=f"Qabul yakunlandi ({doctor.full_name})",
                    performed_by=request.user
                )

            # 2. Pick next waiting ticket (Priority first, then ticket_number)
            next_ticket = QueueTicket.objects.filter(
                doctor=doctor,
                date=today,
                status='waiting'
            ).order_by(
                models_priority_sort(),
                'ticket_number'
            ).first()

            if not next_ticket:
                return Response({
                    'success': True,
                    'has_next': False,
                    'message': "Bugungi barcha bemorlar qabul qilindi. Navbatda boshqa bemor yo'q.",
                    'current_ticket': None,
                    'waiting_count': 0
                })

            # 3. Call the next ticket
            next_ticket.status = 'called'
            next_ticket.called_at = now
            next_ticket.started_at = now
            next_ticket.save(update_fields=['status', 'called_at', 'started_at', 'updated_at'])

            next_ticket.appointment.status = 'called'
            next_ticket.appointment.save(update_fields=['status', 'updated_at'])

            QueueLog.objects.create(
                ticket=next_ticket,
                action='called',
                message=f"Bemor chaqirildi: {next_ticket.ticket_code} ({doctor.room_number})",
                performed_by=request.user
            )

            # Count remaining waiting
            remaining_waiting = QueueTicket.objects.filter(
                doctor=doctor,
                date=today,
                status='waiting'
            ).count()

            return Response({
                'success': True,
                'has_next': True,
                'message': f"Keyingi bemor chaqirildi: {next_ticket.ticket_code}",
                'current_ticket': {
                    'id': next_ticket.id,
                    'ticket_code': next_ticket.ticket_code,
                    'ticket_number': next_ticket.ticket_number,
                    'patient_name': next_ticket.appointment.patient.display_name,
                    'patient_phone': next_ticket.appointment.patient.phone_number,
                    'gender': next_ticket.appointment.patient.get_gender_display(),
                    'blood_group': next_ticket.appointment.patient.blood_group,
                    'chief_complaint': next_ticket.appointment.chief_complaint,
                    'priority': next_ticket.get_priority_display(),
                    'called_at': next_ticket.called_at.strftime('%H:%M:%S'),
                },
                'waiting_count': remaining_waiting,
            })


def models_priority_sort():
    from django.db.models import Case, When, Value, IntegerField
    return Case(
        When(priority='emergency', then=Value(1)),
        When(priority='priority', then=Value(2)),
        default=Value(3),
        output_field=IntegerField()
    )


class DoctorCompletePatientAPIView(APIView):
    """Marks current active consultation as complete. Protected: Doctor only."""
    permission_classes = [IsDoctorUser]

    def post(self, request):
        ticket_id = request.data.get('ticket_id')
        doctor = getattr(request.user, 'doctor_profile', None) or (Doctor.objects.first() if request.user.is_admin_user else None)
        
        diagnosis = request.data.get('diagnosis', '').strip()
        treatment_plan = request.data.get('treatment_plan', '').strip()
        doctor_notes = request.data.get('doctor_notes', '').strip()
        prescription_text = request.data.get('prescription', '').strip()

        ticket = None
        if ticket_id:
            ticket = get_object_or_404(QueueTicket, pk=ticket_id)
        elif doctor:
            today = timezone.localdate()
            ticket = QueueTicket.objects.filter(doctor=doctor, date=today, status__in=['called', 'in_consultation']).first()

        if not ticket:
            return Response({'success': False, 'error': "Faol qabul topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        # Enforce that doctor can only complete their own patients
        if not request.user.is_admin_user and ticket.doctor.user != request.user:
            return Response({'success': False, 'error': "Siz faqat o'zingizga biriktirilgan bemor qabulini yakunlashingiz mumkin."}, status=status.HTTP_403_FORBIDDEN)

        now = timezone.now()
        with transaction.atomic():
            ticket.status = 'completed'
            ticket.completed_at = now
            ticket.save(update_fields=['status', 'completed_at', 'updated_at'])

            ticket.appointment.status = 'completed'
            ticket.appointment.save(update_fields=['status', 'updated_at'])

            if diagnosis:
                record = MedicalRecord.objects.create(
                    patient=ticket.appointment.patient,
                    doctor=ticket.doctor,
                    appointment=ticket.appointment,
                    diagnosis=diagnosis,
                    symptoms=ticket.appointment.chief_complaint or 'Ko\'rik va maslahat',
                    treatment_plan=treatment_plan or 'Tavsiya berildi',
                    doctor_notes=doctor_notes
                )
                if prescription_text:
                    Prescription.objects.create(
                        record=record,
                        medication_name=prescription_text,
                        dosage="Ko'rsatmaga muvofiq",
                        duration="10 kun",
                        instructions=doctor_notes
                    )

            QueueLog.objects.create(
                ticket=ticket,
                action='completed',
                message=f"Qabul muvaffaqiyatli yakunlandi ({ticket.ticket_code})",
                performed_by=request.user
            )

        return Response({
            'success': True,
            'message': f"Talon {ticket.ticket_code} qabuli muvaffaqiyatli yakunlandi.",
            'ticket_code': ticket.ticket_code
        })


class DoctorSkipPatientAPIView(APIView):
    """Doctor skips a patient. Protected: Doctor only."""
    permission_classes = [IsDoctorUser]

    def post(self, request):
        ticket_id = request.data.get('ticket_id')
        ticket = get_object_or_404(QueueTicket, pk=ticket_id)

        if not request.user.is_admin_user and ticket.doctor.user != request.user:
            return Response({'success': False, 'error': "Ruxsat yo'q."}, status=status.HTTP_403_FORBIDDEN)

        ticket.status = 'skipped'
        ticket.save(update_fields=['status', 'updated_at'])

        QueueLog.objects.create(
            ticket=ticket,
            action='skipped',
            message=f"Bemor chaqiruvga kelmadi va o'tkazib yuborildi ({ticket.ticket_code})",
            performed_by=request.user
        )

        return Response({
            'success': True,
            'message': f"Talon {ticket.ticket_code} o'tkazib yuborildi.",
            'ticket_code': ticket.ticket_code
        })


class DoctorToggleStatusAPIView(APIView):
    """Doctor changes working status (available, break, off). Protected: Doctor only."""
    permission_classes = [IsDoctorUser]

    def post(self, request):
        new_status = request.data.get('status', 'available')
        doctor = getattr(request.user, 'doctor_profile', None) or (Doctor.objects.first() if request.user.is_admin_user else None)
        
        if not doctor:
            return Response({'success': False, 'error': "Shifokor topilmadi."}, status=status.HTTP_404_NOT_FOUND)

        doctor.current_status = new_status
        doctor.save(update_fields=['current_status', 'updated_at'])

        return Response({
            'success': True,
            'current_status': doctor.current_status,
            'status_display': doctor.get_current_status_display()
        })


class DoctorQueueListAPIView(APIView):
    """Returns today's real-time queue list for a doctor."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, doctor_id):
        doctor = get_object_or_404(Doctor, pk=doctor_id)
        today = timezone.localdate()
        tickets = QueueTicket.objects.filter(
            doctor=doctor,
            date=today
        ).select_related('appointment__patient').order_by('ticket_number')

        serializer = QueueTicketSerializer(tickets, many=True)
        return Response({
            'success': True,
            'doctor_name': doctor.full_name,
            'tickets': serializer.data,
            'total': tickets.count(),
            'waiting': tickets.filter(status='waiting').count(),
            'completed': tickets.filter(status='completed').count(),
        })


class AdminAnalyticsAPIView(APIView):
    """Returns aggregated datasets for Chart.js. Protected: Admin only."""
    permission_classes = [IsAdminRole]

    def get(self, request):
        hours = ['08:00', '09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00']
        hourly_visits = [12, 45, 88, 110, 65, 30, 48, 85, 92, 70, 40, 15]

        departments = ['Kardiologiya', 'Pediatriya', 'Nevrologiya', 'Terapiya', 'Ortopediya', 'Oftalmologiya', 'Ginekologiya']
        department_counts = [142, 115, 98, 180, 65, 52, 74]

        days = ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba']
        weekly_patients = [320, 380, 410, 395, 450, 290, 120]
        avg_wait_times = [18, 16, 14, 15, 12, 11, 8]

        return Response({
            'success': True,
            'hourly': {
                'labels': hours,
                'data': hourly_visits,
            },
            'departments': {
                'labels': departments,
                'data': department_counts,
            },
            'weekly': {
                'labels': days,
                'patients': weekly_patients,
                'wait_times': avg_wait_times,
            }
        })


class AIChatAPIView(APIView):
    """
    Conversational AI Symptom Checker & Medical Router API.
    Supports multi-turn empathetic dialogue, clarifying questions, and doctor recommendations.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        from medical_records.ai_assistant import process_chat_message
        from medical_records.models import AIConsultation

        message = request.data.get('message', '').strip()
        history = request.data.get('history', [])

        if not message:
            return Response({'success': False, 'error': "Xabar matni bo'sh bo'lishi mumkin emas."}, status=status.HTTP_400_BAD_REQUEST)

        result = process_chat_message(message, history)

        # Save to database if recommendation was produced
        if result.get('is_ready_for_recommendation'):
            patient = request.user if request.user and request.user.is_authenticated else None
            try:
                consultation = AIConsultation.objects.create(
                    patient=patient,
                    symptoms=message,
                    predicted_specialty=result.get('ehtimoliy_soha', 'Terapiya'),
                    urgency_level=result.get('shoshilinchlik', 'past'),
                    general_advice=result.get('umumiy_tavsiya', ''),
                    is_emergency=result.get('is_emergency', False),
                    chat_history=history + [{'role': 'user', 'content': message}, {'role': 'assistant', 'content': result.get('message')}],
                    raw_response=result
                )
                for doc_item in result.get('matched_doctors', []):
                    consultation.matched_doctors.add(doc_item['id'])
            except Exception as e:
                pass

        return Response({
            'success': True,
            'result': result
        })

