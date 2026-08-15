from rest_framework import serializers
from accounts.models import User
from clinics.models import Clinic, Department
from doctors.models import Doctor, Specialty
from appointments.models import Appointment, QueueTicket, QueueLog
from medical_records.models import MedicalRecord, Prescription, LabResult

class UserPublicSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'full_name', 'phone_number', 'blood_group', 'gender']


class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = ['id', 'name', 'icon', 'description']


class ClinicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clinic
        fields = ['id', 'name', 'slug', 'tagline', 'address', 'district', 'phone', 'rating', 'reviews_count', 'is_24_7', 'photo']


class DoctorSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='full_name', read_only=True)
    specialty = serializers.CharField(source='get_primary_specialty', read_only=True)
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)

    class Meta:
        model = Doctor
        fields = [
            'id', 'name', 'specialty', 'clinic_name', 'title', 'room_number',
            'experience_years', 'consultation_fee', 'avg_consultation_time',
            'rating', 'current_status', 'avatar_url'
        ]


class QueueTicketSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='appointment.patient.display_name', read_only=True)
    patient_phone = serializers.CharField(source='appointment.patient.phone_number', read_only=True)
    people_ahead = serializers.SerializerMethodField()
    estimated_wait = serializers.SerializerMethodField()
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)
    room_number = serializers.CharField(source='doctor.room_number', read_only=True)
    clinic_name = serializers.CharField(source='doctor.clinic.name', read_only=True)

    class Meta:
        model = QueueTicket
        fields = [
            'id', 'ticket_code', 'ticket_number', 'status', 'priority',
            'date', 'patient_name', 'patient_phone', 'people_ahead',
            'estimated_wait', 'doctor_name', 'room_number', 'clinic_name',
            'called_at', 'created_at'
        ]

    def get_people_ahead(self, obj):
        return obj.get_people_ahead()

    def get_estimated_wait(self, obj):
        return obj.get_estimated_wait_minutes()


class PrescriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prescription
        fields = ['id', 'medication_name', 'dosage', 'duration', 'instructions']


class MedicalRecordSerializer(serializers.ModelSerializer):
    prescriptions = PrescriptionSerializer(many=True, read_only=True)
    doctor_name = serializers.CharField(source='doctor.full_name', read_only=True)
    patient_name = serializers.CharField(source='patient.display_name', read_only=True)

    class Meta:
        model = MedicalRecord
        fields = [
            'id', 'patient_name', 'doctor_name', 'diagnosis', 'icd_code',
            'symptoms', 'treatment_plan', 'doctor_notes', 'blood_pressure',
            'heart_rate', 'temperature', 'weight', 'follow_up_date',
            'created_at', 'prescriptions'
        ]


class LabResultSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.display_name', read_only=True)
    clinic_name = serializers.CharField(source='clinic.name', read_only=True)

    class Meta:
        model = LabResult
        fields = [
            'id', 'test_name', 'category', 'status', 'result_summary',
            'parameters', 'lab_technician', 'test_date', 'patient_name', 'clinic_name'
        ]
