from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'get_full_name', 'email', 'phone_number', 'role', 'must_change_password', 'is_staff')
    list_filter = ('role', 'must_change_password', 'gender', 'is_staff', 'is_active', 'blood_group')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'phone_number')
    fieldsets = UserAdmin.fieldsets + (
        ('Tibbiy & Profil Ma\'lumotlari', {
            'fields': (
                'role', 'must_change_password', 'phone_number', 'avatar', 'birth_date', 'gender',
                'address', 'blood_group', 'allergies', 'chronic_diseases',
                'emergency_contact_name', 'emergency_contact_phone', 'telegram_id'
            )
        }),
    )
