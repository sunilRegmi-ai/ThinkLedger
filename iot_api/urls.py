from django.urls import path
from . import views

urlpatterns = [
    path('scan/', views.scan_device, name='api_scan_device'),
    path('checkin/', views.checkin_device, name='api_checkin'),
    path('checkout/', views.checkout_device, name='api_checkout'),
    path('status/<str:device_code>/', views.device_status, name='api_device_status'),
]
