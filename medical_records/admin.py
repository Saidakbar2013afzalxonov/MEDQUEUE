from django.contrib import admin
from .models import MedicalRecord, Prescription, LabResult, Review

class PrescriptionInline(admin.TabularInline):
    model = Prescription
    extra = 1

@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'diagnosis', 'blood_pressure', 'created_at')
    list_filter = ('created_at', 'doctor__clinic')
    search_fields = ('patient__username', 'patient__first_name', 'diagnosis', 'symptoms')
    inlines = [PrescriptionInline]

@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('medication_name', 'dosage', 'duration', 'record')
    search_fields = ('medication_name', 'record__patient__username')

@admin.register(LabResult)
class LabResultAdmin(admin.ModelAdmin):
    list_display = ('test_name', 'patient', 'clinic', 'category', 'status', 'test_date')
    list_filter = ('category', 'status', 'test_date', 'clinic')
    search_fields = ('test_name', 'patient__username', 'result_summary')

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('patient', 'clinic', 'doctor', 'rating', 'is_approved', 'created_at')
    list_filter = ('rating', 'is_approved', 'clinic')
    search_fields = ('patient__username', 'clinic__name', 'comment')
