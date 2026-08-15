import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from appointments.models import QueueTicket, Appointment
from accounts.telegram_bot import send_telegram_notification

logger = logging.getLogger(__name__)

@receiver(post_save, sender=QueueTicket)
def queue_ticket_notification_signal(sender, instance, created, **kwargs):
    """
    Triggers Telegram notifications to the patient when a ticket is created or status changes.
    """
    try:
        patient = instance.appointment.patient
        telegram_id = getattr(patient, 'telegram_id', None)
        if not telegram_id:
            return

        doctor = instance.doctor
        clinic = doctor.clinic

        # 1. Ticket Just Created
        if created:
            ahead = instance.get_people_ahead()
            wait_min = instance.get_estimated_wait_minutes()
            msg = (
                f"✅ <b>Navbat muvaffaqiyatli olindi!</b>\n"
                f"────────────────────────────\n"
                f"📋 Talon raqami: <code>{instance.ticket_code}</code>\n"
                f"👨‍⚕️ Shifokor: <b>{doctor.full_name}</b>\n"
                f"🚪 Xona: <b>{doctor.room_number}</b>\n"
                f"🏥 Klinika: <b>{clinic.name}</b>\n\n"
                f"👥 Sizdan oldin: <b>{ahead} kishi</b>\n"
                f"⏱ Taxminiy kutish: <b>~{wait_min} daqiqa</b>\n\n"
                f"Navbatingiz yetib kelganda sizga darhol xabar beramiz!"
            )
            send_telegram_notification(telegram_id, msg)
            return

        # 2. Status Changed to 'called' (Doctor is calling patient)
        if instance.status == 'called':
            msg = (
                f"🔔 <b>DIQQAT! SIZNING NAVBATINGIZ KELDI!</b>\n"
                f"────────────────────────────\n"
                f"📋 Talon: <code>{instance.ticket_code}</code>\n"
                f"👨‍⚕️ Shifokor: <b>{doctor.full_name}</b> sizni kutmoqda.\n"
                f"🚪 Qabul xonasi: <b>{doctor.room_number}</b>\n"
                f"🏥 Klinika: <b>{clinic.name}</b>\n\n"
                f"👉 <i>Iltimos, zudlik bilan shifokor xonasiga kiring!</i>"
            )
            send_telegram_notification(telegram_id, msg)
            return

        # 3. Queue Warning: 1 Person Ahead
        if instance.status == 'waiting':
            ahead = instance.get_people_ahead()
            if ahead == 1:
                msg = (
                    f"⏳ <b>Navbatingiz yaqinlashmoqda!</b>\n"
                    f"────────────────────────────\n"
                    f"Sizdan oldin faqat <b>1 kishi</b> qoldi.\n"
                    f"📋 Talon: <code>{instance.ticket_code}</code>\n"
                    f"🚪 Xona: <b>{doctor.room_number}</b> ({doctor.full_name})\n\n"
                    f"Iltimos, qabul xonasi yaqinida bo'ling."
                )
                send_telegram_notification(telegram_id, msg)
                return

    except Exception as e:
        logger.warning(f"Error in queue_ticket_notification_signal: {e}")
