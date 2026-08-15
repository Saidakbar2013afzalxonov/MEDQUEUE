from django.urls import path
from . import views

app_name = 'clinics'

urlpatterns = [
    path('', views.clinic_list_view, name='list'),
    path('<slug:clinic_slug>/review/add/', views.add_review, name='add_review'),
    path('<slug:slug>/', views.clinic_detail_view, name='detail'),
    path('<slug:slug>/detail/', views.clinic_detail_view, name='clinic_detail'),
]
