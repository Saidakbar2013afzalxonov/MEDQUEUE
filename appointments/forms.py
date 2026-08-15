from django import forms
from django.utils import timezone
from .models import Appointment, QueueTicket
from doctors.models import Doctor
from clinics.models import Clinic

class AppointmentBookingForm(forms.ModelForm):
    priority = forms.ChoiceField(
        choices=QueueTicket.PRIORITY_CHOICES,
        initial='normal',
        label="Ustuvorlik darajasi",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Appointment
        fields = ['clinic', 'doctor', 'appointment_date', 'appointment_type', 'appointment_time', 'chief_complaint']
        widgets = {
            'clinic': forms.Select(attrs={'class': 'form-select select2', 'id': 'id_clinic'}),
            'doctor': forms.Select(attrs={'class': 'form-select select2', 'id': 'id_doctor'}),
            'appointment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'min': str(timezone.localdate())}),
            'appointment_type': forms.Select(attrs={'class': 'form-select', 'id': 'id_appointment_type'}),
            'appointment_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'chief_complaint': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Shikoyatlaringiz yoki tashrif maqsadi haqida qisqacha yozing (masalan: Yurak sohasida sanchiqli og\'riq)...'
            }),
        }

    def __init__(self, *args, **kwargs):
        doctor_id = kwargs.pop('doctor_id', None)
        clinic_id = kwargs.pop('clinic_id', None)
        super().__init__(*args, **kwargs)
        
        self.fields['appointment_date'].initial = timezone.localdate()
        
        if doctor_id:
            try:
                doc = Doctor.objects.get(pk=doctor_id)
                self.fields['doctor'].initial = doc
                self.fields['clinic'].initial = doc.clinic
            except Doctor.DoesNotExist:
                pass
        elif clinic_id:
            try:
                cl = Clinic.objects.get(pk=clinic_id)
                self.fields['clinic'].initial = cl
                self.fields['doctor'].queryset = Doctor.objects.filter(clinic=cl, is_active_today=True)
            except Clinic.DoesNotExist:
                pass
