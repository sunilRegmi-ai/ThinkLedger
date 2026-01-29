from django import forms
from .models import Issuance, Request
from inventory.models import Device
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()

class IssuanceForm(forms.ModelForm):
    class Meta:
        model = Issuance
        fields = ['device', 'issued_to', 'quantity_issued', 'due_date', 'condition_on_issue', 'notes']
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter only available devices for new issuance (or ones that still have quantity)
        devices = Device.objects.filter(status='available')
        self.fields['device'].queryset = devices
        self.fields['device'].label_from_instance = lambda obj: f"{obj.name} ({obj.serial_number}) - {obj.available_quantity} available"
        
        # Filter only students
        self.fields['issued_to'].queryset = User.objects.filter(role='STUDENT')
        
    def clean(self):
        cleaned_data = super().clean()
        device = cleaned_data.get('device')
        quantity_issued = cleaned_data.get('quantity_issued')

        if device and quantity_issued:
            if quantity_issued > device.available_quantity:
                raise ValidationError(f"Only {device.available_quantity} units available for {device.name}.")
            if quantity_issued <= 0:
                raise ValidationError("Quantity must be at least 1.")
        return cleaned_data
