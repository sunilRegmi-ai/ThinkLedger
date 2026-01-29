from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .models import Device, Category, LabLocation
from issuance.models import Issuance, Request
from core.models import Notification
import pandas as pd
from django.contrib import messages
import qrcode
from django.http import HttpResponse
from io import BytesIO
from django.db.models.functions import Coalesce
from django.db import transaction
from django.contrib.auth.decorators import login_required

class DeviceListView(LoginRequiredMixin, ListView):
    model = Device
    template_name = 'inventory/device_list.html'
    context_object_name = 'devices'
    paginate_by = 10

    def get_queryset(self):
        query = self.request.GET.get('q')
        cat_filter = self.request.GET.get('category')
        queryset = Device.objects.all()
        
        if self.request.user.role == 'STUDENT':
            # Students see all sensors or only available other devices?
            # User said "available devices list AND total sensor list"
            # Let's show all devices but they can only request available ones.
            pass
            
        if query:
            queryset = queryset.filter(
                models.Q(name__icontains=query) | 
                models.Q(serial_number__icontains=query) | 
                models.Q(rfid_qr_code__icontains=query)
            )
            
        if cat_filter:
            queryset = queryset.filter(category__name__icontains=cat_filter)
            
        # Annotation for dynamic stock counts if quantity represents total interchangeable items (SKUs)
        # But here, each Device row seems to represent a unique asset (based on unique serial_number).
        # If 'quantity' > 1 implies bulk items, we need to sum up active issuances.
        # Assuming quantity=1 for unique assets (typical for serial_number constrained models), 
        # but let's handle the bulk case if needed:
        queryset = queryset.annotate(
            issued_qty=Coalesce(models.Sum('issuances__quantity_issued', filter=models.Q(issuances__status__in=['active', 'overdue'])), 0),
        )
        # available = total_quantity - issued_count
            
        return queryset

class DeviceDetailView(LoginRequiredMixin, DetailView):
    model = Device
    template_name = 'inventory/device_detail.html'

class DeviceCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Device
    fields = ['name', 'category', 'serial_number', 'rfid_qr_code', 'condition', 'quantity', 'lab_location', 'purchase_date', 'status', 'image']
    template_name = 'inventory/device_form.html'
    success_url = reverse_lazy('inventory_list')

    def test_func(self):
        return self.request.user.role in ['ADMIN', 'STAFF']

class DeviceUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Device
    fields = ['name', 'category', 'serial_number', 'rfid_qr_code', 'condition', 'quantity', 'lab_location', 'purchase_date', 'status', 'image']
    template_name = 'inventory/device_form.html'
    success_url = reverse_lazy('inventory_list')

    def test_func(self):
        return self.request.user.role in ['ADMIN', 'STAFF']

class DeviceDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Device
    template_name = 'inventory/device_confirm_delete.html'
    success_url = reverse_lazy('inventory_list')

    def test_func(self):
        return self.request.user.role == 'ADMIN'

def import_csv(request):
    if request.method == 'POST' and request.FILES['csv_file']:
        csv_file = request.FILES['csv_file']
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'This is not a CSV file')
            return redirect('inventory_list')
        
        try:
            df = pd.read_csv(csv_file)
            for _, row in df.iterrows():
                category, _ = Category.objects.get_or_create(name=row.get('category', 'Uncategorized'))
                location, _ = LabLocation.objects.get_or_create(name=row.get('location', 'Main Lab'))
                
                Device.objects.update_or_create(
                    serial_number=row['serial_number'],
                    defaults={
                        'name': row['name'],
                        'category': category,
                        'rfid_qr_code': row.get('rfid_qr_code', row['serial_number']),
                        'condition': row.get('condition', 'new').lower(),
                        'quantity': int(row.get('quantity', 1)),
                        'lab_location': location,
                        'status': row.get('status', 'available').lower(),
                    }
                )
            messages.success(request, 'Devices imported successfully')
        except Exception as e:
            messages.error(request, f'Error importing CSV: {str(e)}')
            
        return redirect('inventory_list')
    return render(request, 'inventory/import_csv.html')

def export_inventory_csv(request):
    import csv
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Name', 'Category', 'Serial Number', 'RFID/QR', 'Status', 'Location', 'Last Seen'])
    
    for device in Device.objects.all():
        writer.writerow([
            device.name,
            device.category.name if device.category else '',
            device.serial_number,
            device.rfid_qr_code,
            device.status,
            device.lab_location.name if device.lab_location else '',
            device.last_seen
        ])
    return response

def generate_qr(request, pk):
    device = Device.objects.get(pk=pk)
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(device.rfid_qr_code)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return HttpResponse(buffer.getvalue(), content_type="image/png")

@login_required
def request_device(request, pk):
    device = get_object_or_404(Device, pk=pk)
    
    if device.available_quantity <= 0:
        messages.error(request, "This device is currently out of stock.")
        return redirect('device_detail', pk=pk)

    if Request.objects.filter(student=request.user, device=device, status='pending').exists():
        messages.warning(request, "You already have a pending request for this device.")
        return redirect('device_detail', pk=pk)
        
    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        qty = int(request.POST.get('quantity', 1))
        
        if qty > device.available_quantity:
            messages.error(request, f"Requested quantity ({qty}) exceeds available stock ({device.available_quantity}).")
            return redirect('request_device', pk=pk)

        req_obj = Request.objects.create(
            device=device,
            student=request.user,
            reason=reason,
            requested_quantity=qty
        )
        
        # Notify Admins and Staff
        from accounts.models import User
        admins = User.objects.filter(role__in=['ADMIN', 'STAFF'])
        for admin in admins:
            Notification.objects.create(
                user=admin,
                message=f"New Request: {request.user.username} requested {qty}x {device.name}. {'(Joined Queue)' if device.status == 'issued' else ''}"
            )
            
        messages.success(request, f"Request for {device.name} submitted successfully! You are now in the queue.")
        return redirect('dashboard')
        
    return render(request, 'inventory/request_form.html', {'device': device})

@login_required
def manage_requests(request):
    if request.user.role == 'STUDENT':
        return redirect('dashboard')
    
    pending_requests = Request.objects.filter(status='pending').order_by('-request_date')
    return render(request, 'inventory/manage_requests.html', {'requests': pending_requests})

@login_required
def process_request(request, pk, action):
    if request.user.role == 'STUDENT':
        return redirect('dashboard')
        
    req = get_object_or_404(Request, pk=pk)
    if action == 'approve':
        from datetime import timedelta
        from django.utils import timezone
        
        with transaction.atomic():
            req.status = 'approved'
            req.processed_by = request.user
            req.processed_at = timezone.now()
            req.save()
            
            # Check if quantity is still available
            device = req.device
            if req.requested_quantity > device.available_quantity:
                messages.error(request, f"Cannot approve request. Only {device.available_quantity} units available.")
                return redirect('manage_requests')

            # Create Issuance automatically
            Issuance.objects.create(
                device=device,
                issued_to=req.student,
                issued_by=request.user,
                due_date=timezone.now() + timedelta(days=7),
                quantity_issued=req.requested_quantity,
                condition_on_issue=device.condition,
                status='active'
            )
            
            # Update device status
            device.update_status()
            
            messages.success(request, f"Request approved and {req.requested_quantity}x units issued to {req.student.username}")
    elif action == 'reject':
        req.status = 'rejected'
        req.processed_by = request.user
        req.processed_at = timezone.now()
        req.save()
        messages.info(request, "Request rejected.")
        
    return redirect('manage_requests')
