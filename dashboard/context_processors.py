from django.utils import timezone
from appointments.models import QueueTicket

def medqueue_global_context(request):
    """Global context processor for MedQueue Tashkent."""
    context = {
        'app_name': 'MedQueue Tashkent',
        'app_tagline': 'Shifoxonada navbatda kutmang',
        'current_year': timezone.now().year,
        'active_patient_ticket': None,
    }
    
    if request.user.is_authenticated and request.user.is_patient:
        today = timezone.localdate()
        # Check if patient has an active ticket waiting or called today
        active_ticket = QueueTicket.objects.filter(
            appointment__patient=request.user,
            date=today,
            status__in=['waiting', 'called', 'in_consultation']
        ).order_by('-created_at').first()
        context['active_patient_ticket'] = active_ticket

    return context
