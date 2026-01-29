from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from django.conf import settings
from .models import Issuance
from .forms import IssuanceForm
from inventory.models import Device
from accounts.models import User
from core.models import Notification

class IssuanceListView(LoginRequiredMixin, ListView):
    model = Issuance
    template_name = 'issuance/issuance_list.html'
    context_object_name = 'issuances'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Issuance.objects.select_related('device', 'issued_to', 'issued_by').order_by('-issued_date')
        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Search
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(device__name__icontains=search_query) |
                Q(issued_to__username__icontains=search_query) |
                Q(device__serial_number__icontains=search_query)
            )
        
        # If student, show only their issuances
        if self.request.user.role == 'STUDENT':
            queryset = queryset.filter(issued_to=self.request.user)
        
        return queryset

class IssuanceDetailView(LoginRequiredMixin, DetailView):
    model = Issuance
    template_name = 'issuance/issuance_detail.html'
    context_object_name = 'issuance'

class IssueDeviceView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Issuance
    form_class = IssuanceForm
    template_name = 'issuance/issue_device.html'
    success_url = reverse_lazy('issuance_list')
    
    def test_func(self):
        return self.request.user.role in ['ADMIN', 'STAFF']
    
    def form_valid(self, form):
        form.instance.issued_by = self.request.user
        device = form.cleaned_data['device']
        
        # Check student device limit
        student = form.cleaned_data['issued_to']
        active_count = Issuance.objects.filter(issued_to=student, status='active').count()
        max_devices = settings.MAX_DEVICES_PER_STUDENT
        if active_count >= max_devices:
            messages.error(self.request, f'Student has reached maximum device limit ({max_devices})!')
            return self.form_invalid(form)
        
        # Save issuance
        response = super().form_valid(form)
        
        # Update device status based on remaining quantity
        device.update_status()
        
        # Create notification
        Notification.objects.create(
            user=student,
            message=f'{form.instance.quantity_issued}x "{device.name}" has been issued to you. Due date: {form.instance.due_date}'
        )
        
        messages.success(self.request, f'Device issued successfully to {student.username}!')
        return response

@login_required
def return_device(request, pk):
    issuance = get_object_or_404(Issuance, pk=pk)
    
    # Only staff/admin can process returns
    if request.user.role not in ['ADMIN', 'STAFF']:
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('issuance_list')
    
    if request.method == 'POST':
        return_condition = request.POST.get('return_condition')
        return_notes = request.POST.get('return_notes', '')
        
        issuance.returned_date = timezone.now()
        issuance.return_condition = return_condition
        issuance.return_notes = return_notes
        issuance.status = 'returned'
        issuance.save()
        
        # Update device status and condition
        device = issuance.device
        device.condition = return_condition
        device.update_status()
        
        # Create notification
        Notification.objects.create(
            user=issuance.issued_to,
            message=f'Your return of "{device.name}" has been processed.'
        )
        
        messages.success(request, 'Device returned successfully!')
        return redirect('issuance_detail', pk=pk)
    
    return render(request, 'issuance/return_device.html', {'issuance': issuance})

@login_required
def student_issuance_history(request, student_id):
    student = get_object_or_404(User, pk=student_id, role='STUDENT')
    issuances = Issuance.objects.filter(issued_to=student).order_by('-issued_date')
    
    context = {
        'student': student,
        'issuances': issuances,
    }
    return render(request, 'issuance/student_history.html', context)
