import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db import transaction
from django.views.decorators.http import require_POST
from django.utils.text import slugify
from accounts.models import User
from accounts.decorators import patient_required, doctor_required, admin_required
from accounts.forms import (
    AdminDoctorCreateForm, AdminDoctorEditForm,
    AdminResetPasswordForm, generate_secure_password
)
from clinics.models import Clinic, Department
from doctors.models import Doctor, Specialty, DoctorSchedule
from appointments.models import Appointment, QueueTicket, QueueLog
from medical_records.models import MedicalRecord, LabResult, Prescription

def landing_page_view(request):
    """Modern Medical-Tech SaaS Landing Page."""
    clinics = Clinic.objects.all()[:6]
    doctors = Doctor.objects.select_related('user', 'clinic').prefetch_related('specialties').filter(is_active_today=True)[:6]
    specialties = Specialty.objects.all()[:8]
    districts = Clinic.DISTRICT_CHOICES

    total_clinics = Clinic.objects.count()
    total_doctors = Doctor.objects.count()
    total_patients = User.objects.filter(role='patient').count()
    
    demo_doctor = Doctor.objects.first()
    demo_ticket = None
    if demo_doctor:
        today = timezone.localdate()
        demo_ticket = QueueTicket.objects.filter(doctor=demo_doctor, date=today, status='waiting').first()
        if not demo_ticket:
            demo_ticket = QueueTicket.objects.filter(doctor=demo_doctor, date=today).first()

    context = {
        'clinics': clinics,
        'doctors': doctors,
        'specialties': specialties,
        'districts': districts,
        'total_clinics': max(total_clinics, 50),
        'total_doctors': max(total_doctors, 200),
        'total_patients': max(total_patients, 12500),
        'demo_doctor': demo_doctor,
        'demo_ticket': demo_ticket,
    }
    return render(request, 'dashboard/landing.html', context)


@login_required
def dashboard_redirect_view(request):
    """Redirects authenticated users strictly to their role-specific dashboard."""
    if request.user.is_doctor:
        return redirect('dashboard:doctor')
    elif request.user.is_admin_user:
        return redirect('dashboard:admin')
    else:
        return redirect('dashboard:patient')


# ==============================================================================
# PATIENT DASHBOARD (Protected: Patient / Admin only)
# ==============================================================================
@login_required
@patient_required
def patient_dashboard_view(request):
    today = timezone.localdate()
    patient = request.user

    # Active Queue Ticket today
    active_ticket = QueueTicket.objects.filter(
        appointment__patient=patient,
        date=today,
        status__in=['waiting', 'called', 'in_consultation']
    ).select_related('doctor__user', 'doctor__clinic').first()

    people_ahead = active_ticket.get_people_ahead() if active_ticket else 0
    est_wait = active_ticket.get_estimated_wait_minutes() if active_ticket else 0

    # Recent and upcoming appointments
    recent_appointments = Appointment.objects.filter(patient=patient).select_related(
        'doctor__user', 'clinic', 'ticket'
    ).order_by('-appointment_date', '-created_at')[:5]

    # Medical records
    records = MedicalRecord.objects.filter(patient=patient).select_related('doctor__user').order_by('-created_at')[:4]
    
    # Recent Lab results
    labs = LabResult.objects.filter(patient=patient).select_related('clinic').order_by('-test_date')[:3]

    # Top recommended doctors
    recommended_doctors = Doctor.objects.select_related('user', 'clinic').filter(is_active_today=True).order_by('-rating')[:4]

    context = {
        'patient': patient,
        'active_ticket': active_ticket,
        'people_ahead': people_ahead,
        'est_wait': est_wait,
        'recent_appointments': recent_appointments,
        'records': records,
        'labs': labs,
        'recommended_doctors': recommended_doctors,
        'today': today,
    }
    return render(request, 'dashboard/patient_dashboard.html', context)


# ==============================================================================
# DOCTOR DASHBOARD (Protected: Doctor / Admin only)
# ==============================================================================
@login_required
@doctor_required
def doctor_dashboard_view(request):
    doctor = getattr(request.user, 'doctor_profile', None)
    if not doctor and request.user.is_admin_user:
        doctor = Doctor.objects.first()

    if not doctor:
        messages.error(request, "Sizga biriktirilgan shifokor profili topilmadi.")
        return redirect('dashboard:redirect')

    today = timezone.localdate()

    # Today's queue tickets specifically for this doctor
    today_tickets = QueueTicket.objects.filter(
        doctor=doctor,
        date=today
    ).select_related('appointment__patient').order_by('ticket_number')

    current_ticket = today_tickets.filter(status__in=['in_consultation', 'called']).first()
    waiting_tickets = today_tickets.filter(status='waiting')
    completed_tickets = today_tickets.filter(status='completed')
    skipped_tickets = today_tickets.filter(status='skipped')

    context = {
        'doctor': doctor,
        'current_ticket': current_ticket,
        'waiting_tickets': waiting_tickets,
        'completed_tickets': completed_tickets,
        'skipped_tickets': skipped_tickets,
        'today_tickets': today_tickets,
        'total_today': today_tickets.count(),
        'waiting_count': waiting_tickets.count(),
        'completed_count': completed_tickets.count(),
        'skipped_count': skipped_tickets.count(),
        'today': today,
    }
    return render(request, 'dashboard/doctor_dashboard.html', context)


# ==============================================================================
# ADMIN DASHBOARD & ANALYTICS (Protected: Admin only)
# ==============================================================================
@login_required
@admin_required
def admin_dashboard_view(request):
    today = timezone.localdate()

    total_clinics = Clinic.objects.count()
    total_doctors = Doctor.objects.count()
    total_patients = User.objects.filter(role='patient').count()
    total_appointments_today = Appointment.objects.filter(appointment_date=today).count()
    active_queues_today = QueueTicket.objects.filter(date=today, status__in=['waiting', 'called', 'in_consultation']).count()

    doctors = Doctor.objects.select_related('user', 'clinic', 'department').all()
    doctor_summary = []
    for doc in doctors:
        doc_tickets = QueueTicket.objects.filter(doctor=doc, date=today)
        waiting = doc_tickets.filter(status='waiting').count()
        completed = doc_tickets.filter(status='completed').count()
        current = doc_tickets.filter(status__in=['called', 'in_consultation']).first()
        doctor_summary.append({
            'doctor': doc,
            'waiting': waiting,
            'completed': completed,
            'current': current,
            'total': doc_tickets.count(),
        })

    recent_logs = QueueLog.objects.select_related('ticket__doctor__user', 'ticket__appointment__patient').order_by('-timestamp')[:10]

    context = {
        'total_clinics': total_clinics,
        'total_doctors': total_doctors,
        'total_patients': total_patients,
        'total_appointments_today': total_appointments_today,
        'active_queues_today': active_queues_today,
        'doctor_summary': doctor_summary,
        'recent_logs': recent_logs,
        'today': today,
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


# ==============================================================================
# ADMIN DOCTOR MANAGEMENT CRUD (Protected: Admin only)
# ==============================================================================

@login_required
@admin_required
def admin_doctors_list_view(request):
    """Admin view to manage all doctors."""
    doctors = Doctor.objects.select_related('user', 'clinic', 'department').prefetch_related('specialties').all()
    
    # Retrieve one-time newly created doctor credentials from session if present
    credentials_banner = request.session.pop('newly_created_doctor', None)
    
    return render(request, 'dashboard/admin_doctors_list.html', {
        'doctors': doctors,
        'credentials_banner': credentials_banner
    })


def _generate_unique_username(first_name, last_name, phone_number):
    """Generates a clean, unique username for a new doctor."""
    base_name = slugify(f"dr_{first_name}_{last_name}").replace('-', '_')
    if not base_name or base_name == 'dr__':
        digits = re.sub(r'\D', '', phone_number or '')
        base_name = f"dr_{digits}" if digits else "dr_doctor"
    
    username = base_name
    counter = 1
    while User.objects.filter(username=username).exists():
        counter += 1
        username = f"{base_name}_{counter}"
    return username


@login_required
@admin_required
def admin_doctor_create_view(request):
    """
    Admin creates a new doctor account.
    Generates unique username (if not supplied) and a strong random password (via Python secrets).
    Marks must_change_password=True.
    """
    if request.method == 'POST':
        form = AdminDoctorCreateForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                first_name = form.cleaned_data['first_name'].strip()
                last_name = form.cleaned_data['last_name'].strip()
                phone_number = form.cleaned_data['phone_number'].strip()
                custom_username = form.cleaned_data.get('username')
                
                # 1. Determine unique username
                username = custom_username.strip() if custom_username else _generate_unique_username(first_name, last_name, phone_number)
                
                # 2. Generate secure random password
                generated_password = generate_secure_password(12)
                
                # 3. Determine queue prefix
                queue_prefix = form.cleaned_data.get('queue_prefix')
                if not queue_prefix:
                    queue_prefix = first_name[0].upper() if first_name else 'D'

                # 4. Create User with role='doctor', is_staff=False, must_change_password=True
                doctor_user = User(
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    email=form.cleaned_data.get('email', ''),
                    phone_number=phone_number,
                    gender=form.cleaned_data['gender'],
                    role='doctor',
                    is_staff=False,
                    is_superuser=False,
                    must_change_password=True
                )
                if 'avatar' in request.FILES:
                    doctor_user.avatar = request.FILES['avatar']
                doctor_user.set_password(generated_password)
                doctor_user.save()

                # 5. Create Doctor Profile with gender-appropriate avatar
                gender_val = form.cleaned_data.get('gender', 'male')
                auto_avatar_url = f"https://api.dicebear.com/7.x/personas/svg?seed={username}&gender={gender_val}&clothingColor=blue,sky,teal"
                
                doctor = Doctor.objects.create(
                    user=doctor_user,
                    clinic=form.cleaned_data['clinic'],
                    gender=gender_val,
                    title=form.cleaned_data.get('title', 'Oliy toifali shifokor'),
                    room_number=form.cleaned_data.get('room_number', '101-xona'),
                    experience_years=form.cleaned_data.get('experience_years', 5),
                    consultation_fee=form.cleaned_data.get('consultation_fee', 150000),
                    avg_consultation_time=form.cleaned_data.get('avg_consultation_time', 15),
                    queue_prefix=queue_prefix,
                    bio=form.cleaned_data.get('bio', ''),
                    photo_url=auto_avatar_url if 'avatar' not in request.FILES else '',
                    is_active_today=True,
                    current_status='available'
                )
                doctor.specialties.set(form.cleaned_data['specialties'])

                # 6. Create Default Weekly Schedule (Mon - Sat, 09:00 - 17:00)
                for day in range(6):
                    DoctorSchedule.objects.create(
                        doctor=doctor,
                        day_of_week=day,
                        start_time="09:00",
                        end_time="17:00"
                    )

            # Save credentials to session for one-time display on the list page
            request.session['newly_created_doctor'] = {
                'name': doctor.full_name,
                'username': doctor_user.username,
                'password': generated_password,
                'phone': doctor_user.phone_number,
                'clinic': doctor.clinic.name,
                'room': doctor.room_number,
            }

            messages.success(request, f"Shifokor {doctor.full_name} muvaffaqiyatli yaratildi!")
            return redirect('dashboard:admin_doctors_list')
    else:
        form = AdminDoctorCreateForm()

    return render(request, 'dashboard/admin_doctor_form.html', {'form': form, 'is_create': True})


@login_required
@admin_required
def admin_doctor_edit_view(request, pk):
    """Admin edits doctor details."""
    doctor = get_object_or_404(Doctor.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        form = AdminDoctorEditForm(request.POST, request.FILES, instance=doctor)
        if form.is_valid():
            with transaction.atomic():
                doc = form.save()
                # Update user fields
                doc.user.first_name = form.cleaned_data['first_name']
                doc.user.last_name = form.cleaned_data['last_name']
                doc.user.phone_number = form.cleaned_data['phone_number']
                doc.user.email = form.cleaned_data['email']
                if 'avatar' in request.FILES:
                    doc.user.avatar = request.FILES['avatar']
                doc.user.save()

            messages.success(request, f"Shifokor {doctor.full_name} ma'lumotlari muvaffaqiyatli yangilandi.")
            return redirect('dashboard:admin_doctors_list')
    else:
        form = AdminDoctorEditForm(instance=doctor)

    return render(request, 'dashboard/admin_doctor_form.html', {'form': form, 'doctor': doctor, 'is_create': False})


@login_required
@admin_required
def admin_doctor_reset_password_view(request, pk):
    """Admin sets a new temporary password for a doctor and flags must_change_password."""
    doctor = get_object_or_404(Doctor.objects.select_related('user'), pk=pk)
    if request.method == 'POST':
        form = AdminResetPasswordForm(request.POST)
        if form.is_valid():
            new_pass = form.cleaned_data['new_password']
            doctor.user.set_password(new_pass)
            doctor.user.must_change_password = True
            doctor.user.save(update_fields=['password', 'must_change_password'])
            
            request.session['newly_created_doctor'] = {
                'name': doctor.full_name,
                'username': doctor.user.username,
                'password': new_pass,
                'phone': doctor.user.phone_number,
                'clinic': doctor.clinic.name,
                'room': doctor.room_number,
            }
            messages.success(request, f"Shifokor {doctor.full_name} paroli yangilandi.")
            return redirect('dashboard:admin_doctors_list')
    else:
        form = AdminResetPasswordForm()

    return render(request, 'dashboard/admin_reset_password.html', {'form': form, 'doctor': doctor})


@login_required
@admin_required
@require_POST
def admin_doctor_delete_view(request, pk):
    """Admin deletes a doctor."""
    doctor = get_object_or_404(Doctor, pk=pk)
    name = doctor.full_name
    doctor.user.delete() # cascades to doctor
    messages.success(request, f"Shifokor {name} tizimdan o'chirildi.")
    return redirect('dashboard:admin_doctors_list')


@login_required
@admin_required
@require_POST
def admin_doctor_toggle_status_view(request, pk):
    """Admin toggles doctor active status."""
    doctor = get_object_or_404(Doctor, pk=pk)
    doctor.is_active_today = not doctor.is_active_today
    doctor.save(update_fields=['is_active_today'])
    status_str = "faollashtirildi" if doctor.is_active_today else "to'xtatildi (deaktivatsiya qilindi)"
    messages.info(request, f"Shifokor {doctor.full_name} holati {status_str}.")
    return redirect('dashboard:admin_doctors_list')
