from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    path('book/', views.book_appointment_view, name='book'),
    path('book/doctor/<int:doctor_id>/', views.book_appointment_view, name='book_doctor'),
    path('quick-walkin/<int:doctor_id>/', views.quick_book_walkin, name='quick_walkin'),
    path('queue/<str:ticket_code>/', views.queue_track_view, name='queue_track'),
    path('my-queue/', views.my_active_queue_view, name='my_queue'),
    path('history/', views.appointment_history_view, name='history'),
    path('cancel/<int:pk>/', views.cancel_appointment_view, name='cancel'),
    path('display/doctor/<int:doctor_id>/', views.waiting_room_display_view, name='tv_display_doctor'),
    path('display/clinic/<slug:clinic_slug>/', views.waiting_room_display_view, name='tv_display_clinic'),
    path('display/', views.waiting_room_display_view, name='tv_display_default'),
]
