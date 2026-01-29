from django.db import models
from django.utils.translation import gettext_lazy as _

class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

class LabLocation(models.Model):
    name = models.CharField(max_length=100)
    room_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.name} ({self.room_number})" if self.room_number else self.name

class Device(models.Model):
    STATUS_CHOICES = (
        ('available', 'Available'),
        ('issued', 'Issued'),
        ('maintenance', 'Maintenance'),
        ('lost', 'Lost'),
    )
    CONDITION_CHOICES = (
        ('new', 'New'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
        ('broken', 'Broken'),
    )

    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='devices')
    serial_number = models.CharField(max_length=100, unique=True)
    rfid_qr_code = models.CharField(max_length=255, unique=True, verbose_name="RFID/QR Code")
    condition = models.CharField(max_length=10, choices=CONDITION_CHOICES, default='new')
    quantity = models.PositiveIntegerField(default=1)
    lab_location = models.ForeignKey(LabLocation, on_delete=models.SET_NULL, null=True, related_name='devices')
    purchase_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    image = models.ImageField(upload_to='device_images/', blank=True, null=True)
    last_seen = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.serial_number})"

    @property
    def available_quantity(self):
        from issuance.models import Issuance
        issued_qty = Issuance.objects.filter(
            device=self, 
            status__in=['active', 'overdue']
        ).aggregate(models.Sum('quantity_issued'))['quantity_issued__sum'] or 0
        return max(0, self.quantity - issued_qty)

    def update_status(self):
        if self.available_quantity <= 0:
            self.status = 'issued'
        else:
            self.status = 'available'
        self.save()
