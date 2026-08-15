from django.contrib import admin
from .models import Appointment, QueueTicket, QueueLog

class TicketInline(admin.StackedInline):
    model = QueueTicket
    extra = 0
    readonly_fields = ('ticket_code', 'ticket_number', 'date', 'called_at', 'started_at', 'completed_at', 'created_at')

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'clinic', 'appointment_date', 'appointment_type', 'status', 'created_at')
    list_filter = ('status', 'appointment_type', 'appointment_date', 'clinic')
    search_fields = ('patient__username', 'patient__first_name', 'patient__last_name', 'doctor__user__first_name', 'chief_complaint')
    inlines = [TicketInline]

@admin.register(QueueTicket)
class QueueTicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_code', 'doctor', 'patient_name', 'date', 'status', 'priority', 'called_at', 'created_at')
    list_filter = ('status', 'priority', 'date', 'doctor__clinic')
    search_fields = ('ticket_code', 'appointment__patient__username', 'appointment__patient__first_name', 'doctor__user__last_name')

    def patient_name(self, obj):
        return obj.appointment.patient.display_name
    patient_name.short_description = "Bemor"

@admin.register(QueueLog)
class QueueLogAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'action', 'message', 'performed_by', 'timestamp')
    list_filter = ('action', 'timestamp')
    search_fields = ('ticket__ticket_code', 'message')
