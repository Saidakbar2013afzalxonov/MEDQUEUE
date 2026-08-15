from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from clinics.models import Clinic
from doctors.models import Doctor
from appointments.models import Appointment

class MedicalRecord(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='medical_records', verbose_name=_('Bemor'))
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='issued_records', verbose_name=_('Shifokor'))
    appointment = models.ForeignKey(Appointment, on_delete=models.SET_NULL, null=True, blank=True, related_name='medical_records', verbose_name=_('Uchrashuv'))
    diagnosis = models.CharField(max_length=255, verbose_name=_('Tashxis (Diagnoz)'))
    icd_code = models.CharField(max_length=20, blank=True, verbose_name=_('XKT-10 (ICD-10) kodi'))
    symptoms = models.TextField(verbose_name=_('Shikoyat va alomatlar'))
    objective_examination = models.TextField(blank=True, verbose_name=_('Ob\'ektiv ko\'rik ma\'lumotlari'))
    treatment_plan = models.TextField(verbose_name=_('Davolash rejasi'))
    doctor_notes = models.TextField(blank=True, verbose_name=_('Shifokor tavsiyalari va xulosasi'))
    blood_pressure = models.CharField(max_length=20, blank=True, default='120/80', verbose_name=_('Qon bosimi (mm sim. ust.)'))
    heart_rate = models.PositiveIntegerField(null=True, blank=True, default=75, verbose_name=_('Puls (zarba/daq)'))
    temperature = models.DecimalField(max_digits=4, decimal_places=1, default=36.6, null=True, blank=True, verbose_name=_('Harorat (°C)'))
    weight = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name=_('Vazn (kg)'))
    follow_up_date = models.DateField(null=True, blank=True, verbose_name=_('Keyingi ko\'rik sanasi'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Tibbiy karta yozuvi')
        verbose_name_plural = _('Tibbiy karta yozuvlari')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.patient.get_full_name()} - {self.diagnosis} ({self.created_at.strftime('%d.%m.%Y')})"


class Prescription(models.Model):
    record = models.ForeignKey(MedicalRecord, on_delete=models.CASCADE, related_name='prescriptions', verbose_name=_('Tibbiy yozuv'))
    medication_name = models.CharField(max_length=200, verbose_name=_('Dori nomi va dozasi'))
    dosage = models.CharField(max_length=150, verbose_name=_('Qabul qilish tartibi (doza)'))
    duration = models.CharField(max_length=100, default='10 kun', verbose_name=_('Davomiyligi'))
    instructions = models.TextField(blank=True, verbose_name=_('Qo\'llash bo\'yicha maxsus ko\'rsatmalar'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Retsept')
        verbose_name_plural = _('Retseptlar')

    def __str__(self):
        return f"{self.medication_name} - {self.dosage}"


class LabResult(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Tahlil qilinmoqda'),
        ('ready', 'Natija tayyor'),
        ('urgent', 'Shoshilinch / Patologiya'),
    ]

    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lab_results', verbose_name=_('Bemor'))
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, blank=True, related_name='ordered_labs', verbose_name=_('Buyurgan shifokor'))
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='lab_results', verbose_name=_('Klinika'))
    test_name = models.CharField(max_length=200, verbose_name=_('Tahlil turi / Nomi'))
    category = models.CharField(max_length=100, default='Klinik laboratoriya', verbose_name=_('Bo\'lim'))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ready', verbose_name=_('Holat'))
    result_summary = models.TextField(verbose_name=_('Qisqacha xulosa'))
    parameters = models.JSONField(default=list, blank=True, help_text="Tahlil parametrlari ro'yxati: [{'name': 'Gemoglobin', 'value': '145 g/l', 'normal': '130-160', 'status': 'normal'}]")
    lab_technician = models.CharField(max_length=150, default='Dr. Dilnoza Karimova', verbose_name=_('Laborant / Shifokor'))
    test_date = models.DateField(default=timezone.localdate, verbose_name=_('Tahlil topshirilgan sana'))
    file = models.FileField(upload_to='lab_reports/', null=True, blank=True, verbose_name=_('PDF / Surat hujjati'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Laboratoriya tahlili')
        verbose_name_plural = _('Laboratoriya tahlillari')
        ordering = ['-test_date', '-created_at']

    def __str__(self):
        return f"{self.test_name} - {self.patient.get_full_name()} ({self.test_date})"


class AIConsultation(models.Model):
    URGENCY_CHOICES = [
        ('past', 'Past (Rejali / Oddiy)'),
        ('o\'rta', 'O\'rta (Shifokor ko\'rigi tavsiya etiladi)'),
        ('yuqori', 'Yuqori (Shoshilinch / Zudlik bilan)'),
    ]

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_consultations',
        verbose_name=_('Bemor')
    )
    symptoms = models.TextField(verbose_name=_('Bemor shikoyati'))
    predicted_specialty = models.CharField(max_length=100, verbose_name=_('Tavsiya etilgan mutaxassislik'))
    urgency_level = models.CharField(max_length=20, choices=URGENCY_CHOICES, default='past', verbose_name=_('Shoshilinchlik darajasi'))
    general_advice = models.TextField(verbose_name=_('Umumiy parvarish tavsiyalari'))
    is_emergency = models.BooleanField(default=False, verbose_name=_('Tez tibbiy yordam zarurmi'))
    matched_doctors = models.ManyToManyField(Doctor, blank=True, related_name='ai_recommendations', verbose_name=_('Tavsiya qilingan shifokorlar'))
    chat_history = models.JSONField(default=list, blank=True, verbose_name=_('Suhbat tarixi'))
    raw_response = models.JSONField(default=dict, blank=True, verbose_name=_('AI javob strukturasi'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Yaratilgan vaqt'))

    class Meta:
        verbose_name = _('AI Simptom Konsultatsiyasi')
        verbose_name_plural = _('AI Simptom Konsultatsiyalari')
        ordering = ['-created_at']

    def __str__(self):
        return f"AI Konsultatsiya: {self.predicted_specialty} ({self.get_urgency_level_display()}) - {self.created_at.strftime('%d.%m.%Y %H:%M')}"


class Review(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews', verbose_name=_('Bemor'))
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews', verbose_name=_('Shifokor'))
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='reviews', verbose_name=_('Klinika'))
    rating = models.PositiveSmallIntegerField(default=5, verbose_name=_('Baho (1-5)'))
    comment = models.TextField(verbose_name=_('Fikr-mulohaza'))
    is_approved = models.BooleanField(default=True, verbose_name=_('Tasdiqlangan'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Sharh / Fikr')
        verbose_name_plural = _('Sharhlar va baholar')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.patient.username} -> {self.clinic.name} ({self.rating}★)"
