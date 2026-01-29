from django.db import models
from django.conf import settings
from inventory.models import Device

class Request(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='requests')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='device_requests')
    request_date = models.DateTimeField(auto_now_add=True)
    reason = models.TextField(blank=True)
    requested_quantity = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_requests')
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Request for {self.device.name} by {self.student.username}"

class Issuance(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('returned', 'Returned'),
        ('overdue', 'Overdue'),
        ('lost', 'Lost'),
    )

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='issuances')
    issued_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='borrowed_items')
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='processed_issuances')
    issued_date = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField(null=True, blank=True)
    returned_date = models.DateTimeField(null=True, blank=True)
    quantity_issued = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    condition_on_issue = models.CharField(max_length=100, default='good')
    return_condition = models.CharField(max_length=100, blank=True, null=True)
    return_notes = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.device.name} issued to {self.issued_to.username}"
    
    def is_overdue(self):
        from django.utils import timezone
        if self.status == 'active' and self.due_date:
            return timezone.now() > self.due_date
        return False
