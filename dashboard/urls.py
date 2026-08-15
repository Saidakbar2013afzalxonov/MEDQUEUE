from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Landing & Redirects
    path('', views.landing_page_view, name='landing'),
    path('dashboard/redirect/', views.dashboard_redirect_view, name='redirect'),
    
    # 👤 Patient Role Dashboard
    path('patient/dashboard/', views.patient_dashboard_view, name='patient'),
    
    # 👨‍⚕️ Doctor Role Dashboard
    path('doctor/dashboard/', views.doctor_dashboard_view, name='doctor'),
    
    # 👑 Admin Role Dashboard & Analytics
    path('admin/dashboard/', views.admin_dashboard_view, name='admin'),
    
    # 👑 Admin Doctor Management (CRUD)
    path('admin/doctors/', views.admin_doctors_list_view, name='admin_doctors_list'),
    path('admin/doctors/create/', views.admin_doctor_create_view, name='admin_doctor_create'),
    path('admin/doctors/add/', views.admin_doctor_create_view, name='admin_doctor_add'),
    path('admin/doctors/<int:pk>/edit/', views.admin_doctor_edit_view, name='admin_doctor_edit'),
    path('admin/doctors/<int:pk>/delete/', views.admin_doctor_delete_view, name='admin_doctor_delete'),
    path('admin/doctors/<int:pk>/reset-password/', views.admin_doctor_reset_password_view, name='admin_doctor_reset_password'),
    path('admin/doctors/<int:pk>/toggle-status/', views.admin_doctor_toggle_status_view, name='admin_doctor_toggle_status'),
]
