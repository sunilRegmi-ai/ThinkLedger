from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from inventory.models import Device, Category
from issuance.models import Issuance, Request
from core.models import Notification
from django.db.models import Count, Sum
from django.utils import timezone

@login_required
def dashboard(request):
    user = request.user
    
    if user.role == 'STUDENT':
        my_borrowed = Issuance.objects.filter(issued_to=user, status='active')
        my_requests = Request.objects.filter(student=user).order_by('-request_date')
        
        # Student specific stats
        total_sensors = Device.objects.filter(category__name__icontains='Sensor').count()
        available_devices = Device.objects.filter(status='available').count()
        overdue_my = Issuance.objects.filter(issued_to=user, status='active', due_date__lt=timezone.now()).count()
        
        context = {
            'my_borrowed': my_borrowed,
            'my_requests': my_requests,
            'total_sensors': total_sensors,
            'available_devices': available_devices,
            'overdue_my': overdue_my,
        }
        return render(request, 'core/student_dashboard.html', context)
    
    # Admin/Staff View
    total_stock = Device.objects.aggregate(total=Sum('quantity'))['total'] or 0
    total_types = Device.objects.count()
    issued_devices = Device.objects.filter(status='issued').count()
    available_devices = Device.objects.filter(status='available').count()
    maintenance_devices = Device.objects.filter(status='maintenance').count()
    
    overdue_count = Issuance.objects.filter(status='active', due_date__lt=timezone.now()).count()
    pending_requests = Request.objects.filter(status='pending').count()
    pending_queue = Request.objects.filter(status='pending').order_by('request_date')[:10]
    
    notifications = Notification.objects.filter(user=user, is_read=False)[:5]
    
    recent_issuances = Issuance.objects.order_by('-issued_date')[:5]
    
    # Category stats
    categories = Category.objects.annotate(device_count=Count('devices'))
    
    # Most used devices
    most_used = Device.objects.annotate(issuance_count=Count('issuances')).order_by('-issuance_count')[:5]
    
    # Condition distribution
    condition_stats = Device.objects.values('condition').annotate(count=Count('condition'))
    
    context = {
        'total_stock': total_stock,
        'total_types': total_types,
        'issued_devices': issued_devices,
        'available_devices': available_devices,
        'maintenance_devices': maintenance_devices,
        'overdue_count': overdue_count,
        'pending_requests': pending_requests,
        'pending_queue': pending_queue,
        'notifications': notifications,
        'recent_issuances': recent_issuances,
        'categories': categories,
        'most_used': most_used,
        'condition_stats': condition_stats,
    }
    return render(request, 'core/dashboard.html', context)

def reports_view(request):
    # Placeholder for reports
    return render(request, 'core/reports.html')
