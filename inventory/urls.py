from django.urls import path
from . import views

urlpatterns = [
    path('', views.DeviceListView.as_view(), name='inventory_list'),
    path('add/', views.DeviceCreateView.as_view(), name='device_add'),
    path('<int:pk>/', views.DeviceDetailView.as_view(), name='device_detail'),
    path('<int:pk>/edit/', views.DeviceUpdateView.as_view(), name='device_edit'),
    path('<int:pk>/delete/', views.DeviceDeleteView.as_view(), name='device_delete'),
    path('<int:pk>/qr/', views.generate_qr, name='device_qr'),
    path('import-csv/', views.import_csv, name='import_csv'),
    path('export-csv/', views.export_inventory_csv, name='export_inventory_csv'),
    path('<int:pk>/request/', views.request_device, name='request_device'),
    path('requests/', views.manage_requests, name='manage_requests'),
    path('requests/<int:pk>/<str:action>/', views.process_request, name='process_request'),
]
