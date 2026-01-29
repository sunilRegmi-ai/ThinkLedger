from django.urls import path
from . import views

urlpatterns = [
    path('', views.IssuanceListView.as_view(), name='issuance_list'),
    path('issue/', views.IssueDeviceView.as_view(), name='issue_device'),
    path('<int:pk>/', views.IssuanceDetailView.as_view(), name='issuance_detail'),
    path('<int:pk>/return/', views.return_device, name='return_device'),
    path('student/<int:student_id>/', views.student_issuance_history, name='student_issuance_history'),
]
