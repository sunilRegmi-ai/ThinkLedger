from django.db import models
from inventory.models import Device
from django.conf import settings
import secrets

class ScannerLog(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='scan_logs')
    scan_time = models.DateTimeField(auto_now_add=True)
    scanner_id = models.CharField(max_length=100)
    action = models.CharField(max_length=50) # scan_only, auto_checkout, auto_checkin

    def __str__(self):
        return f"Scan: {self.device.name} at {self.scan_time}"

class APIKey(models.Model):
    """API key for authenticating IoT devices and scanners"""
    key = models.CharField(max_length=64, unique=True, editable=False)
    name = models.CharField(max_length=100, help_text="Descriptive name for this API key")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='api_keys'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    last_used = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.key[:16]}...)"
    
    def save(self, *args, **kwargs):
        if not self.key:
            self.key = self.generate_key()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_key():
        """Generate a secure random API key"""
        return secrets.token_urlsafe(48)
