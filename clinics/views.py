from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Clinic, Department
from .forms import ReviewForm
from doctors.models import Doctor, Specialty
from medical_records.models import Review

def clinic_list_view(request):
    query = request.GET.get('q', '').strip()
    district = request.GET.get('district', '').strip()
    specialty_id = request.GET.get('specialty', '').strip()
    is_24_7 = request.GET.get('is_24_7', '')

    clinics = Clinic.objects.all()

    if query:
        clinics = clinics.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(address__icontains=query) |
            Q(departments__name__icontains=query)
        ).distinct()

    if district:
        clinics = clinics.filter(district=district)

    if specialty_id:
        clinics = clinics.filter(doctors__specialties__id=specialty_id).distinct()

    if is_24_7 == '1':
        clinics = clinics.filter(is_24_7=True)

    districts = Clinic.DISTRICT_CHOICES
    specialties = Specialty.objects.all()

    context = {
        'clinics': clinics,
        'districts': districts,
        'specialties': specialties,
        'selected_district': district,
        'selected_specialty': specialty_id,
        'query': query,
        'is_24_7': is_24_7,
        'total_clinics': clinics.count(),
    }
    return render(request, 'clinics/clinic_list.html', context)


def clinic_detail_view(request, slug):
    clinic = get_object_or_404(Clinic, slug=slug)
    departments = clinic.departments.all()
    doctors = clinic.doctors.select_related('user', 'department').prefetch_related('specialties').filter(is_active_today=True)
    reviews = clinic.reviews.select_related('patient').order_by('-created_at')[:10]

    form = ReviewForm()

    context = {
        'clinic': clinic,
        'departments': departments,
        'doctors': doctors,
        'reviews': reviews,
        'form': form,
    }
    return render(request, 'clinics/clinic_detail.html', context)


@login_required
def add_review(request, clinic_slug):
    clinic = get_object_or_404(Clinic, slug=clinic_slug)
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.clinic = clinic
            review.patient = request.user
            review.save()
            messages.success(request, "Fikringiz muvaffaqiyatli qabul qilindi!")
            return redirect('clinics:detail', slug=clinic_slug)
    else:
        form = ReviewForm()
    return render(request, 'clinics/add_review.html', {'form': form, 'clinic': clinic})
