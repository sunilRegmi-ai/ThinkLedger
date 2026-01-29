from functools import wraps
from django.http import JsonResponse
from django.utils import timezone
from .models import APIKey

def api_key_required(view_func):
    """
    Decorator to require API key authentication for IoT API endpoints.
    
    Usage:
        @api_key_required
        def my_api_view(request):
            ...
    
    API key should be provided in the 'X-API-Key' header.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Get API key from header
        api_key = request.headers.get('X-API-Key') or request.GET.get('api_key')
        
        if not api_key:
            return JsonResponse({
                'error': 'API key required',
                'message': 'Please provide an API key in the X-API-Key header'
            }, status=401)
        
        # Validate API key
        try:
            key_obj = APIKey.objects.get(key=api_key, is_active=True)
            
            # Update last_used timestamp
            key_obj.last_used = timezone.now()
            key_obj.save(update_fields=['last_used'])
            
            # Add API key object to request for potential use in view
            request.api_key = key_obj
            
        except APIKey.DoesNotExist:
            return JsonResponse({
                'error': 'Invalid API key',
                'message': 'The provided API key is invalid or has been deactivated'
            }, status=403)
        
        return view_func(request, *args, **kwargs)
    
    return wrapper
