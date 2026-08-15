from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Appointment, QueueTicket, QueueLog
from .forms import AppointmentBookingForm
from doctors.models import Doctor
from clinics.models import Clinic

@login_required
def book_appointment_view(request, doctor_id=None):
    clinic_id = request.GET.get('clinic')
    doctor_obj = None
    if doctor_id:
        doctor_obj = get_object_or_404(Doctor, pk=doctor_id)

    if request.method == 'POST':
        form = AppointmentBookingForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.patient = request.user
            priority = form.cleaned_data.get('priority', 'normal')
            
            # Save appointment
            appointment.save()
            
            # Generate queue ticket atomically
            ticket = QueueTicket.generate_next_ticket(
                doctor=appointment.doctor,
                appointment=appointment,
                priority=priority
            )
            
            messages.success(
                request,
                f"Navbat muvaffaqiyatli olindi! Sizning talon raqamingiz: {ticket.ticket_code}"
            )
            return redirect('appointments:queue_track', ticket_code=ticket.ticket_code)
    else:
        initial = {}
        if doctor_obj:
            initial['doctor'] = doctor_obj
            initial['clinic'] = doctor_obj.clinic
        elif clinic_id:
            initial['clinic'] = clinic_id
            
        form = AppointmentBookingForm(initial=initial, doctor_id=doctor_id, clinic_id=clinic_id)

    context = {
        'form': form,
        'selected_doctor': doctor_obj,
    }
    return render(request, 'appointments/book.html', context)


@login_required
def quick_book_walkin(request, doctor_id):
    """One-click instant walk-in queue generator."""
    doctor = get_object_or_404(Doctor, pk=doctor_id)
    today = timezone.localdate()

    # Create appointment
    appointment = Appointment.objects.create(
        patient=request.user,
        doctor=doctor,
        clinic=doctor.clinic,
        appointment_date=today,
        appointment_type='online_queue',
        status='in_queue',
        chief_complaint='Tezkor onlayn navbat'
    )

    ticket = QueueTicket.generate_next_ticket(
        doctor=doctor,
        appointment=appointment,
        priority='normal'
    )

    messages.success(request, f"Tezkor navbat olindi! Talon: {ticket.ticket_code}")
    return redirect('appointments:queue_track', ticket_code=ticket.ticket_code)


def queue_track_view(request, ticket_code):
    """Live queue tracking screen with real-time countdown, people ahead, wait time, and audio alerts."""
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

    # Progress estimation: initial queue size vs remaining
    total_today = QueueTicket.objects.filter(doctor=ticket.doctor, date=ticket.date).count()
    progress_pct = 100 if ticket.status == 'completed' else (
        90 if ticket.status in ['called', 'in_consultation'] else (
            max(10, int(((ticket.ticket_number - people_ahead) / max(ticket.ticket_number, 1)) * 100))
        )
    )

    context = {
        'ticket': ticket,
        'doctor': ticket.doctor,
        'clinic': ticket.doctor.clinic,
        'people_ahead': people_ahead,
        'est_wait': est_wait,
        'current_active': current_active,
        'progress_pct': progress_pct,
        'is_my_turn': ticket.status in ['called', 'in_consultation'],
    }
    return render(request, 'appointments/queue_track.html', context)


@login_required
def my_active_queue_view(request):
    """Redirects patient to their current active queue ticket or history."""
    today = timezone.localdate()
    active_ticket = QueueTicket.objects.filter(
        appointment__patient=request.user,
        date=today,
        status__in=['waiting', 'called', 'in_consultation']
    ).order_by('-created_at').first()

    if active_ticket:
        return redirect('appointments:queue_track', ticket_code=active_ticket.ticket_code)
    
    messages.info(request, "Sizda hozirda faol navbat mavjud emas. Yangi navbat olishingiz mumkin.")
    return redirect('appointments:book')


@login_required
def appointment_history_view(request):
    appointments = Appointment.objects.filter(patient=request.user).select_related(
        'doctor__user', 'clinic', 'ticket'
    ).order_by('-created_at')

    status_filter = request.GET.get('status')
    if status_filter:
        appointments = appointments.filter(status=status_filter)

    context = {
        'appointments': appointments,
        'selected_status': status_filter,
    }
    return render(request, 'appointments/history.html', context)


@login_required
@require_POST
def cancel_appointment_view(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk, patient=request.user)
    if appointment.status in ['completed', 'cancelled']:
        messages.warning(request, "Bu qabulni bekor qilib bo'lmaydi.")
    else:
        appointment.status = 'cancelled'
        appointment.save()
        if hasattr(appointment, 'ticket'):
            ticket = appointment.ticket
            ticket.status = 'cancelled'
            ticket.save()
            QueueLog.objects.create(
                ticket=ticket,
                action='cancelled',
                message="Bemor navbatni bekor qildi.",
                performed_by=request.user
            )
        messages.success(request, "Navbat muvaffaqiyatli bekor qilindi.")

    return redirect('appointments:history')


def waiting_room_display_view(request, doctor_id=None, clinic_slug=None):
    """Fullscreen TV monitor mode for waiting rooms in clinics."""
    doctor = None
    clinic = None
    today = timezone.localdate()

    if doctor_id:
        doctor = get_object_or_404(Doctor.objects.select_related('user', 'clinic'), pk=doctor_id)
        clinic = doctor.clinic
        tickets = QueueTicket.objects.filter(doctor=doctor, date=today).order_by('ticket_number')
    elif clinic_slug:
        clinic = get_object_or_404(Clinic, slug=clinic_slug)
        tickets = QueueTicket.objects.filter(doctor__clinic=clinic, date=today).order_by('ticket_number')
    else:
        doctor = Doctor.objects.first()
        clinic = doctor.clinic if doctor else None
        tickets = QueueTicket.objects.filter(doctor=doctor, date=today).order_by('ticket_number') if doctor else []

    current_ticket = tickets.filter(status__in=['called', 'in_consultation']).first() if tickets else None
    next_tickets = tickets.filter(status='waiting')[:6] if tickets else []

    context = {
        'doctor': doctor,
        'clinic': clinic,
        'current_ticket': current_ticket,
        'next_tickets': next_tickets,
        'today': today,
        'is_tv_mode': True,
    }
    return render(request, 'appointments/tv_display.html', context)
