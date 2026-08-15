from django.shortcuts import render, get_object_or_404
from django.db.models import Q
from django.utils import timezone
from .models import Doctor, Specialty
from clinics.models import Clinic
from appointments.models import QueueTicket

def doctor_list_view(request):
    query = request.GET.get('q', '').strip()
    specialty_id = request.GET.get('specialty', '').strip()
    clinic_id = request.GET.get('clinic', '').strip()
    available_only = request.GET.get('available', '')

    doctors = Doctor.objects.select_related('user', 'clinic', 'department').prefetch_related('specialties').all()

    if query:
        doctors = doctors.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(specialties__name__icontains=query) |
            Q(clinic__name__icontains=query) |
            Q(bio__icontains=query)
        ).distinct()

    if specialty_id:
        doctors = doctors.filter(specialties__id=specialty_id)

    if clinic_id:
        doctors = doctors.filter(clinic_id=clinic_id)

    if available_only == '1':
        doctors = doctors.filter(is_active_today=True, current_status='available')

    specialties = Specialty.objects.all()
    clinics = Clinic.objects.all()
    today = timezone.localdate()

    # Annotate with today's waiting count for each doctor
    doctor_data = []
    for doc in doctors:
        waiting_count = QueueTicket.objects.filter(
            doctor=doc,
            date=today,
            status__in=['waiting', 'called', 'in_consultation']
        ).count()
        doctor_data.append({
            'doctor': doc,
            'waiting_count': waiting_count,
            'est_wait': waiting_count * doc.avg_consultation_time,
        })

    context = {
        'doctor_data': doctor_data,
        'specialties': specialties,
        'clinics': clinics,
        'selected_specialty': specialty_id,
        'selected_clinic': clinic_id,
        'available_only': available_only,
        'query': query,
        'total_doctors': len(doctor_data),
    }
    return render(request, 'doctors/doctor_list.html', context)


def doctor_detail_view(request, pk):
    doctor = get_object_or_404(
        Doctor.objects.select_related('user', 'clinic', 'department').prefetch_related('specialties', 'schedules'),
        pk=pk
    )
    today = timezone.localdate()
    
    # Active queue for today
    today_tickets = QueueTicket.objects.filter(
        doctor=doctor,
        date=today
    ).order_by('ticket_number')

    waiting_count = today_tickets.filter(status__in=['waiting', 'called', 'in_consultation']).count()
    current_patient = today_tickets.filter(status__in=['in_consultation', 'called']).first()
    reviews = doctor.reviews.select_related('patient').order_by('-created_at')[:10]

    context = {
        'doctor': doctor,
        'schedules': doctor.schedules.all(),
        'waiting_count': waiting_count,
        'est_wait_minutes': waiting_count * doctor.avg_consultation_time,
        'current_patient': current_patient,
        'reviews': reviews,
        'today': today,
    }
    return render(request, 'doctors/doctor_detail.html', context)
