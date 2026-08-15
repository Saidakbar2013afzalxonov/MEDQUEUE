from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    ROLE_CHOICES = [
        ('patient', 'Bemor (Patient)'),
        ('doctor', 'Shifokor (Doctor)'),
        ('operator', 'Operator / Qabulxona'),
        ('admin', 'Klinika Administratori'),
        ('superadmin', 'Superadmin'),
    ]

    GENDER_CHOICES = [
        ('male', 'Erkak'),
        ('female', 'Ayol'),
        ('other', 'Boshqa'),
    ]

    BLOOD_GROUPS = [
        ('A+', 'A (II) Rh+'),
        ('A-', 'A (II) Rh-'),
        ('B+', 'B (III) Rh+'),
        ('B-', 'B (III) Rh-'),
        ('AB+', 'AB (IV) Rh+'),
        ('AB-', 'AB (IV) Rh-'),
        ('O+', 'O (I) Rh+'),
        ('O-', 'O (I) Rh-'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='patient', verbose_name=_('Foydalanuvchi roli'))
    phone_number = models.CharField(max_length=25, unique=True, null=True, blank=True, verbose_name=_('Telefon raqami'))
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name=_('Profil rasmi'))
    birth_date = models.DateField(null=True, blank=True, verbose_name=_('Tug\'ilgan sana'))
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='male', verbose_name=_('Jinsi'))
    address = models.CharField(max_length=255, blank=True, verbose_name=_('Manzil / Yashash joyi'))
    blood_group = models.CharField(max_length=5, choices=BLOOD_GROUPS, blank=True, verbose_name=_('Qon guruhi'))
    allergies = models.TextField(blank=True, verbose_name=_('Allergiyalar / Qarshi ko\'rsatmalar'))
    chronic_diseases = models.TextField(blank=True, verbose_name=_('Surunkali kasalliklar'))
    emergency_contact_name = models.CharField(max_length=100, blank=True, verbose_name=_('Favqulodda bog\'lanish (Ism)'))
    emergency_contact_phone = models.CharField(max_length=25, blank=True, verbose_name=_('Favqulodda bog\'lanish (Tel)'))
    telegram_id = models.CharField(max_length=50, blank=True, null=True, unique=True, db_index=True, verbose_name=_('Telegram ID'))
    must_change_password = models.BooleanField(default=False, verbose_name=_('Parolni majburiy o\'zgartirish'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Foydalanuvchi')
        verbose_name_plural = _('Foydalanuvchilar')
        ordering = ['-date_joined']

    def __str__(self):
        full_name = self.get_full_name()
        return f"{full_name if full_name else self.username} ({self.get_role_display()})"

    @property
    def is_patient(self):
        return self.role == 'patient'

    @property
    def is_doctor(self):
        return self.role == 'doctor'

    @property
    def is_admin_user(self):
        return self.role in ['admin', 'superadmin'] or self.is_superuser

    @property
    def display_name(self):
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip()
        return self.username
