from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from inventory.models import Device
from issuance.models import Issuance
from .decorators import api_key_required
import json

@csrf_exempt
@api_key_required
@require_http_methods(["POST"])
def scan_device(request):
    """Generic scan endpoint - logs device scan timestamp"""
    try:
        data = json.loads(request.body)
        device_code = data.get('device_code')  # QR or RFID code
        
        if not device_code:
            return JsonResponse({'error': 'device_code is required'}, status=400)
        
        device = Device.objects.filter(rfid_qr_code=device_code).first()
        if not device:
            return JsonResponse({'error': 'Device not found'}, status=404)
        
        device.last_seen = timezone.now()
        device.save()
        
        return JsonResponse({
            'success': True,
            'device': {
                'id': device.id,
                'name': device.name,
                'serial_number': device.serial_number,
                'status': device.status,
                'condition': device.condition,
            }
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@api_key_required
@require_http_methods(["POST"])
def checkin_device(request):
    """Check-in device (mark as available)"""
    try:
        data = json.loads(request.body)
        device_code = data.get('device_code')
        
        if not device_code:
            return JsonResponse({'error': 'device_code is required'}, status=400)
        
        device = Device.objects.filter(rfid_qr_code=device_code).first()
        if not device:
            return JsonResponse({'error': 'Device not found'}, status=404)
        
        device.status = 'available'
        device.last_seen = timezone.now()
        device.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Device {device.name} checked in successfully',
            'device_id': device.id,
            'status': device.status
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@api_key_required
@require_http_methods(["POST"])
def checkout_device(request):
    """Check-out device (mark as issued)"""
    try:
        data = json.loads(request.body)
        device_code = data.get('device_code')
        student_id = data.get('student_id')
        
        if not device_code or not student_id:
            return JsonResponse({'error': 'device_code and student_id are required'}, status=400)
        
        device = Device.objects.filter(rfid_qr_code=device_code).first()
        if not device:
            return JsonResponse({'error': 'Device not found'}, status=404)
        
        if device.status != 'available':
            return JsonResponse({'error': 'Device is not available'}, status=400)
        
        device.status = 'issued'
        device.last_seen = timezone.now()
        device.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Device {device.name} checked out successfully',
            'device_id': device.id,
            'status': device.status
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@api_key_required
@require_http_methods(["GET"])
def device_status(request, device_code):
    """Get current device status"""
    try:
        device = Device.objects.filter(rfid_qr_code=device_code).first()
        if not device:
            return JsonResponse({'error': 'Device not found'}, status=404)
        
        # Check if currently issued
        current_issuance = Issuance.objects.filter(
            device=device,
            status='active'
        ).select_related('issued_to').first()
        
        response_data = {
            'device': {
                'id': device.id,
                'name': device.name,
                'serial_number': device.serial_number,
                'status': device.status,
                'condition': device.condition,
                'last_seen': device.last_seen.isoformat() if device.last_seen else None,
            }
        }
        
        if current_issuance:
            response_data['issuance'] = {
                'issued_to': current_issuance.issued_to.username,
                'issued_date': current_issuance.issued_date.isoformat(),
                'due_date': current_issuance.due_date.isoformat() if current_issuance.due_date else None,
                'is_overdue': current_issuance.is_overdue(),
            }
        
        return JsonResponse(response_data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
