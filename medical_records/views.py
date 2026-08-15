from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from .models import MedicalRecord, Prescription, LabResult, Review, AIConsultation
from .ai_assistant import analyze_symptoms_with_ai, process_chat_message
from appointments.models import Appointment
from clinics.models import Clinic
from doctors.models import Doctor

def ai_assistant_view(request):
    """
    AI Symptom Checker & Medical Router View (Interactive Chat).
    """
    recent_logs = []
    if request.user.is_authenticated:
        recent_logs = AIConsultation.objects.filter(patient=request.user).prefetch_related('matched_doctors')[:5]

    context = {
        'recent_logs': recent_logs,
    }
    return render(request, 'medical_records/ai_assistant.html', context)


@login_required
def medical_records_list_view(request):
    if request.user.is_doctor:
        records = MedicalRecord.objects.filter(doctor__user=request.user).select_related('patient', 'doctor').prefetch_related('prescriptions')
        ai_logs = AIConsultation.objects.none()
    elif request.user.is_admin_user:
        records = MedicalRecord.objects.all().select_related('patient', 'doctor').prefetch_related('prescriptions')
        ai_logs = AIConsultation.objects.all()[:10]
    else:
        records = MedicalRecord.objects.filter(patient=request.user).select_related('doctor__user', 'doctor__clinic').prefetch_related('prescriptions')
        ai_logs = AIConsultation.objects.filter(patient=request.user)

    context = {
        'records': records,
        'ai_logs': ai_logs,
    }
    return render(request, 'medical_records/record_list.html', context)


@login_required
def medical_record_detail_view(request, pk):
    record = get_object_or_404(
        MedicalRecord.objects.select_related('patient', 'doctor__user', 'doctor__clinic', 'doctor__department').prefetch_related('prescriptions'),
        pk=pk
    )

    # Permission check: either owner patient, issuing doctor, or admin
    if not (request.user == record.patient or (request.user.is_doctor and record.doctor.user == request.user) or request.user.is_admin_user):
        messages.error(request, "Ushbu tibbiy yozuvni ko'rish huquqiga ega emassiz.")
        return redirect('medical_records:list')

    context = {
        'record': record,
        'prescriptions': record.prescriptions.all(),
    }
    return render(request, 'medical_records/record_detail.html', context)


@login_required
def lab_results_list_view(request):
    if request.user.is_doctor:
        labs = LabResult.objects.filter(doctor__user=request.user).select_related('patient', 'clinic')
    elif request.user.is_admin_user:
        labs = LabResult.objects.all().select_related('patient', 'clinic', 'doctor')
    else:
        labs = LabResult.objects.filter(patient=request.user).select_related('clinic', 'doctor__user')

    category_filter = request.GET.get('category')
    if category_filter:
        labs = labs.filter(category=category_filter)

    categories = LabResult.objects.values_list('category', flat=True).distinct()

    context = {
        'labs': labs,
        'categories': categories,
        'selected_category': category_filter,
    }
    return render(request, 'medical_records/lab_list.html', context)


@login_required
def lab_result_detail_view(request, pk):
    lab = get_object_or_404(LabResult.objects.select_related('patient', 'doctor__user', 'clinic'), pk=pk)

    if not (request.user == lab.patient or (request.user.is_doctor and lab.doctor and lab.doctor.user == request.user) or request.user.is_admin_user):
        messages.error(request, "Ushbu tahlil natijasini ko'rish huquqiga ega emassiz.")
        return redirect('medical_records:lab_list')

    return render(request, 'medical_records/lab_detail.html', {'lab': lab})
