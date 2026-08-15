"""
URL configuration for medqueue project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from medical_records.views import ai_assistant_view

urlpatterns = [
    # Main Dashboards & Role-based routes
    path('', include('dashboard.urls')),
    
    # Direct AI Assistant route
    path('ai-assistant/', ai_assistant_view, name='ai_assistant_root'),
    
    # Django Built-in Admin
    path('django-admin/', admin.site.urls),
    
    # App routes
    path('accounts/', include('accounts.urls')),
    path('clinics/', include('clinics.urls')),
    path('doctors/', include('doctors.urls')),
    path('appointments/', include('appointments.urls')),
    path('medical-records/', include('medical_records.urls')),
    path('api/v1/', include('api.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
