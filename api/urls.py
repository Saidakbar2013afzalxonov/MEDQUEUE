from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    path('queue/status/<str:ticket_code>/', views.LiveQueueStatusAPIView.as_view(), name='queue_status'),
    path('doctor/next-patient/', views.DoctorNextPatientAPIView.as_view(), name='doctor_next_patient'),
    path('doctor/complete-patient/', views.DoctorCompletePatientAPIView.as_view(), name='doctor_complete_patient'),
    path('doctor/skip-patient/', views.DoctorSkipPatientAPIView.as_view(), name='doctor_skip_patient'),
    path('doctor/toggle-status/', views.DoctorToggleStatusAPIView.as_view(), name='doctor_toggle_status'),
    path('doctor/queue-list/<int:doctor_id>/', views.DoctorQueueListAPIView.as_view(), name='doctor_queue_list'),
    path('admin/analytics/', views.AdminAnalyticsAPIView.as_view(), name='admin_analytics'),
    path('ai/chat/', views.AIChatAPIView.as_view(), name='ai_chat'),
]
