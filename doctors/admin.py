from django.contrib import admin
from .models import Doctor, Specialty, DoctorSchedule

class ScheduleInline(admin.TabularInline):
    model = DoctorSchedule
    extra = 1

@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'clinic', 'department', 'room_number', 'consultation_fee', 'avg_consultation_time', 'rating', 'current_status', 'is_active_today')
    list_filter = ('clinic', 'department', 'current_status', 'is_active_today', 'specialties')
    search_fields = ('user__first_name', 'user__last_name', 'clinic__name', 'title')
    filter_horizontal = ('specialties',)
    inlines = [ScheduleInline]

@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'day_of_week', 'start_time', 'end_time', 'max_patients', 'is_active')
    list_filter = ('day_of_week', 'is_active', 'doctor__clinic')
