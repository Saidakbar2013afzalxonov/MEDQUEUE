from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from clinics.models import Clinic, Department

class Specialty(models.Model):
    name = models.CharField(max_length=120, unique=True, verbose_name=_('Mutaxassislik nomi'))
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    icon = models.CharField(max_length=50, default='bi-heart-pulse-fill', verbose_name=_('Ikonka'))
    description = models.TextField(blank=True, verbose_name=_('Tavsif'))

    class Meta:
        verbose_name = _('Mutaxassislik')
        verbose_name_plural = _('Mutaxassisliklar')
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
            # Ensure unique slug
            unique_slug = self.slug
            num = 1
            while Specialty.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{self.slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)


class Doctor(models.Model):
    STATUS_CHOICES = [
        ('available', 'Qabulda (Navbat ochiq)'),
        ('break', 'Tanaffusda (15 min)'),
        ('busy', 'Amaliyotda / Band'),
        ('off', 'Ish kuni tugadi'),
    ]

    GENDER_CHOICES = [
        ('male', 'Erkak'),
        ('female', 'Ayol'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='doctor_profile', verbose_name=_('Foydalanuvchi'))
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='doctors', verbose_name=_('Klinika'))
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='doctors', verbose_name=_('Bo\'lim'))
    specialties = models.ManyToManyField(Specialty, related_name='doctors', verbose_name=_('Mutaxassisliklar'))
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='male', verbose_name=_('Jinsi'))
    title = models.CharField(max_length=150, default='Oliy toifali shifokor', verbose_name=_('Unvoni / Ilmiy darajasi'))
    room_number = models.CharField(max_length=50, default='204-xona', verbose_name=_('Xona raqami'))
    experience_years = models.PositiveIntegerField(default=8, verbose_name=_('Ish tajribasi (yil)'))
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=0, default=150000, verbose_name=_('Qabul narxi (UZS)'))
    avg_consultation_time = models.PositiveIntegerField(default=15, verbose_name=_('O\'rtacha qabul vaqti (daqiqa)'))
    rating = models.FloatField(default=4.9, verbose_name=_('Reyting'))
    review_count = models.PositiveIntegerField(default=0, verbose_name=_('Sharhlar soni'))
    bio = models.TextField(blank=True, verbose_name=_('Shifokor haqida / Bio'))
    education = models.TextField(blank=True, verbose_name=_('Ta\'lim va malaka oshirish'))
    is_active_today = models.BooleanField(default=True, verbose_name=_('Bugun ishda'))
    current_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name=_('Hozirgi holat'))
    photo = models.ImageField(upload_to='doctors/', null=True, blank=True, verbose_name=_('Surat'))
    photo_url = models.URLField(blank=True, verbose_name=_('Tashqi surat havolasi'))
    queue_prefix = models.CharField(max_length=5, default='A', verbose_name=_('Navbat prefiksi (masalan: A, B, K)'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Shifokor')
        verbose_name_plural = _('Shifokorlar')
        ordering = ['-rating', 'user__last_name']

    def __str__(self):
        return f"Dr. {self.user.get_full_name()} ({self.get_primary_specialty()})"

    def get_primary_specialty(self):
        first = self.specialties.first()
        return first.name if first else "Umumiy amaliyot shifokori"

    @property
    def full_name(self):
        name = self.user.get_full_name()
        return f"Dr. {name}" if name else f"Dr. {self.user.username}"

    @property
    def avatar_url(self):
        if self.photo:
            return self.photo.url
        if self.photo_url:
            return self.photo_url
        if self.user.avatar:
            return self.user.avatar.url
        
        # Gender-appropriate distinct avatar generator
        g = self.gender or (self.user.gender if hasattr(self, 'user') and self.user else 'male')
        seed = self.user.username if hasattr(self, 'user') and self.user else f"dr_{self.id}"
        if g == 'female':
            return f"https://api.dicebear.com/7.x/personas/svg?seed={seed}&gender=female&clothingColor=blue,sky,teal"
        return f"https://api.dicebear.com/7.x/personas/svg?seed={seed}&gender=male&clothingColor=blue,sky,teal"


class DoctorSchedule(models.Model):
    DAYS_OF_WEEK = [
        (0, 'Dushanba'),
        (1, 'Seshanba'),
        (2, 'Chorshanba'),
        (3, 'Payshanba'),
        (4, 'Juma'),
        (5, 'Shanba'),
        (6, 'Yakshanba'),
    ]

    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='schedules', verbose_name=_('Shifokor'))
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK, verbose_name=_('Hafta kuni'))
    start_time = models.TimeField(default='09:00', verbose_name=_('Ish boshlanishi'))
    end_time = models.TimeField(default='17:00', verbose_name=_('Ish tugashi'))
    break_start = models.TimeField(default='13:00', null=True, blank=True, verbose_name=_('Tushlik boshlanishi'))
    break_end = models.TimeField(default='14:00', null=True, blank=True, verbose_name=_('Tushlik tugashi'))
    max_patients = models.PositiveIntegerField(default=30, verbose_name=_('Maksimal bemorlar soni'))
    is_active = models.BooleanField(default=True, verbose_name=_('Faol'))

    class Meta:
        verbose_name = _('Shifokor ish jadvali')
        verbose_name_plural = _('Shifokor ish jadvallari')
        unique_together = ('doctor', 'day_of_week')
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.doctor.full_name} - {self.get_day_of_week_display()}"
