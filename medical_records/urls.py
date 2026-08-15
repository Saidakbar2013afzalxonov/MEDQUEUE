from django.urls import path
from . import views

app_name = 'medical_records'

urlpatterns = [
    path('', views.medical_records_list_view, name='list'),
    path('ai-assistant/', views.ai_assistant_view, name='ai_assistant'),
    path('<int:pk>/', views.medical_record_detail_view, name='detail'),
    path('labs/', views.lab_results_list_view, name='lab_list'),
    path('labs/<int:pk>/', views.lab_result_detail_view, name='lab_detail'),
]
