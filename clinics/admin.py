from django.contrib import admin
from .models import Clinic, Department

class DepartmentInline(admin.TabularInline):
    model = Department
    extra = 1

@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = ('name', 'district', 'phone', 'rating', 'reviews_count', 'is_24_7', 'is_verified')
    list_filter = ('district', 'is_24_7', 'is_verified')
    search_fields = ('name', 'address', 'district', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [DepartmentInline]

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'clinic', 'floor', 'icon')
    list_filter = ('clinic', 'floor')
    search_fields = ('name', 'clinic__name')
