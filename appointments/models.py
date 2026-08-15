from django.db import models, transaction
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from clinics.models import Clinic
from doctors.models import Doctor

class Appointment(models.Model):
    TYPE_CHOICES = [
        ('online_queue', 'Onlayn Jonli Navbat'),
        ('scheduled', 'Belgilangan Vaqtli Qabul'),
        ('emergency', 'Shoshilinch / Favqulodda'),
    ]

    STATUS_CHOICES = [
        ('in_queue', 'Navbatda kutmoqda'),
        ('called', 'Chaqirildi (Sizning navbatingiz!)'),
        ('in_progress', 'Qabul jarayonida'),
        ('completed', 'Qabul tugallandi'),
        ('cancelled', 'Bekor qilindi'),
        ('skipped', 'O\'tkazib yuborildi / Qoldirildi'),
    ]

    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='appointments', verbose_name=_('Bemor'))
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='appointments', verbose_name=_('Shifokor'))
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name='appointments', verbose_name=_('Klinika'))
    appointment_date = models.DateField(default=timezone.localdate, verbose_name=_('Qabul sanasi'))
    appointment_time = models.TimeField(null=True, blank=True, verbose_name=_('Qabul vaqti'))
    appointment_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='online_queue', verbose_name=_('Qabul turi'))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_queue', verbose_name=_('Holati'))
    chief_complaint = models.TextField(blank=True, verbose_name=_('Shikoyatlar / Alomatlar'))
    notes = models.TextField(blank=True, verbose_name=_('Qo\'shimcha eslatmalar'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Uchrashuv / Qabul')
        verbose_name_plural = _('Uchrashuvlar / Qabullar')
        ordering = ['-appointment_date', '-created_at']

    def __str__(self):
        return f"{self.patient.get_full_name() or self.patient.username} -> {self.doctor.full_name} ({self.appointment_date})"


class QueueTicket(models.Model):
    STATUS_CHOICES = [
        ('waiting', 'Kutmoqda'),
        ('called', 'Chaqirildi (Xonaga kiring)'),
        ('in_consultation', 'Qabulda'),
        ('completed', 'Tugallandi'),
        ('skipped', 'O\'tkazib yuborildi'),
        ('cancelled', 'Bekor qilindi'),
    ]

    PRIORITY_CHOICES = [
        ('normal', 'Oddiy'),
        ('priority', 'Imtiyozli (Keksalar / Homilador)'),
        ('emergency', 'Favqulodda'),
    ]

    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='ticket', verbose_name=_('Uchrashuv'))
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='tickets', verbose_name=_('Shifokor'))
    date = models.DateField(default=timezone.localdate, verbose_name=_('Navbat sanasi'))
    ticket_number = models.PositiveIntegerField(verbose_name=_('Navbat tartib raqami'))
    ticket_code = models.CharField(max_length=15, db_index=True, verbose_name=_('Navbat kodi (A-024)'))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='waiting', db_index=True, verbose_name=_('Holat'))
    priority = models.CharField(max_length=15, choices=PRIORITY_CHOICES, default='normal', verbose_name=_('Ustuvorlik'))
    called_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Chaqirilgan vaqt'))
    started_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Qabul boshlangan vaqt'))
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Qabul tugagan vaqt'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Navbat taloni (Queue Ticket)')
        verbose_name_plural = _('Navbat talonlari')
        unique_together = ('doctor', 'date', 'ticket_number')
        ordering = ['date', 'ticket_number']

    def __str__(self):
        return f"{self.ticket_code} - {self.doctor.full_name} ({self.get_status_display()})"

    @classmethod
    def generate_next_ticket(cls, doctor, appointment, priority='normal'):
        """Atomically allocates the next sequential ticket number for the doctor today."""
        with transaction.atomic():
            today = timezone.localdate()
            last_ticket = cls.objects.filter(doctor=doctor, date=today).order_by('-ticket_number').first()
            next_num = (last_ticket.ticket_number + 1) if last_ticket else 1
            code = f"{doctor.queue_prefix}-{next_num:03d}"
            
            ticket = cls.objects.create(
                appointment=appointment,
                doctor=doctor,
                date=today,
                ticket_number=next_num,
                ticket_code=code,
                priority=priority,
                status='waiting'
            )
            QueueLog.objects.create(
                ticket=ticket,
                action='created',
                message=f"Talon {code} yaratildi va navbatga qo'shildi."
            )
            return ticket

    def get_people_ahead(self):
        """Returns the number of patients waiting or called ahead of this ticket today."""
        if self.status in ['in_consultation', 'completed', 'cancelled']:
            return 0
        if self.status == 'called':
            return 0
            
        # Count tickets waiting before this one for the same doctor and date
        ahead_count = QueueTicket.objects.filter(
            doctor=self.doctor,
            date=self.date,
            status__in=['waiting', 'called', 'in_consultation'],
            ticket_number__lt=self.ticket_number
        ).count()
        return ahead_count

    def get_estimated_wait_minutes(self):
        """Calculates estimated wait time in minutes."""
        if self.status in ['called', 'in_consultation']:
            return 0
        if self.status in ['completed', 'cancelled']:
            return 0
        people = self.get_people_ahead()
        avg_time = self.doctor.avg_consultation_time or 15
        return (people + 1) * avg_time if people > 0 else avg_time

    @property
    def current_active_ticket(self):
        """Returns the current ticket being served by this doctor."""
        return QueueTicket.objects.filter(
            doctor=self.doctor,
            date=self.date,
            status__in=['in_consultation', 'called']
        ).order_by('-updated_at').first()


class QueueLog(models.Model):
    ticket = models.ForeignKey(QueueTicket, on_delete=models.CASCADE, related_name='logs', verbose_name=_('Navbat taloni'))
    action = models.CharField(max_length=50, verbose_name=_('Amal'))
    message = models.CharField(max_length=255, verbose_name=_('Xabar'))
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_('Bajargan foydalanuvchi'))
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Navbat jurnali')
        verbose_name_plural = _('Navbat jurnallari')
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.ticket.ticket_code} - {self.action} ({self.timestamp.strftime('%H:%M:%S')})"
