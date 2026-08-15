from django.db import models
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

class Clinic(models.Model):
    DISTRICT_CHOICES = [
        ('Yunusobod', 'Yunusobod tumani'),
        ('Chilonzor', 'Chilonzor tumani'),
        ('Mirzo Ulug\'bek', 'Mirzo Ulug\'bek tumani'),
        ('Yakkasaroy', 'Yakkasaroy tumani'),
        ('Shayxontohur', 'Shayxontohur tumani'),
        ('Mirobod', 'Mirobod tumani'),
        ('Uchtepa', 'Uchtepa tumani'),
        ('Yashnobod', 'Yashnobod tumani'),
        ('Olmazor', 'Olmazor tumani'),
        ('Sergeli', 'Sergeli tumani'),
        ('Bektemir', 'Bektemir tumani'),
        ('Yangihayot', 'Yangihayot tumani'),
    ]

    name = models.CharField(max_length=200, verbose_name=_('Klinika nomi'))
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    tagline = models.CharField(max_length=255, blank=True, verbose_name=_('Shior / Qisqacha tavsif'))
    description = models.TextField(verbose_name=_('Batafsil ma\'lumot'))
    address = models.CharField(max_length=300, verbose_name=_('Aniq manzil'))
    district = models.CharField(max_length=50, choices=DISTRICT_CHOICES, default='Yunusobod', verbose_name=_('Tuman'))
    phone = models.CharField(max_length=50, verbose_name=_('Telefon raqami'))
    email = models.EmailField(blank=True, verbose_name=_('Email'))
    website = models.URLField(blank=True, verbose_name=_('Veb-sayt'))
    image = models.ImageField(upload_to='clinics/', null=True, blank=True, verbose_name=_('Klinika surati'))
    image_url = models.URLField(blank=True, verbose_name=_('Tashqi rasm havolasi'))
    rating = models.FloatField(default=4.8, verbose_name=_('Reyting'))
    reviews_count = models.PositiveIntegerField(default=0, verbose_name=_('Sharhlar soni'))
    is_verified = models.BooleanField(default=True, verbose_name=_('Tasdiqlangan'))
    is_24_7 = models.BooleanField(default=False, verbose_name=_('24/7 ishlaydi'))
    opening_time = models.CharField(max_length=100, default='08:00 - 20:00 (Du - Shan)', verbose_name=_('Ish vaqti'))
    latitude = models.FloatField(default=41.311081, verbose_name=_('Kenglik (Lat)'))
    longitude = models.FloatField(default=69.240562, verbose_name=_('Uzunlik (Lng)'))
    features = models.JSONField(default=list, blank=True, help_text="Afzalliklar ro'yxati (masalan: ['24/7 Shoshilinch', 'MRT 3.0T', 'Bepul Wi-Fi'])")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Klinika')
        verbose_name_plural = _('Klinikalar')
        ordering = ['-rating', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
            # Ensure unique slug
            unique_slug = self.slug
            num = 1
            while Clinic.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{self.slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    @property
    def photo(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        return 'https://images.unsplash.com/photo-1586773860418-d37222d8fce3?auto=format&fit=crop&w=800&q=80'


class Department(models.Model):
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='departments', verbose_name=_('Klinika'))
    name = models.CharField(max_length=150, verbose_name=_('Bo\'lim nomi'))
    icon = models.CharField(max_length=50, default='bi-heart-pulse', verbose_name=_('Ikonka (Bootstrap icon)'))
    floor = models.CharField(max_length=50, default='2-qavat', verbose_name=_('Qavat / Bino'))
    description = models.TextField(blank=True, verbose_name=_('Bo\'lim haqida'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Bo\'lim')
        verbose_name_plural = _('Bo\'limlar')
        unique_together = ('clinic', 'name')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.clinic.name}"
