from django.contrib import admin
from .models import ScannerLog, APIKey

@admin.register(ScannerLog)
class ScannerLogAdmin(admin.ModelAdmin):
    list_display = ('device', 'scan_time', 'scanner_id', 'action')
    list_filter = ('action', 'scan_time', 'scanner_id')
    search_fields = ('device__name', 'device__serial_number', 'scanner_id')
    readonly_fields = ('scan_time',)
    date_hierarchy = 'scan_time'
    ordering = ('-scan_time',)

@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = ('name', 'key_preview', 'created_by', 'created_at', 'is_active', 'last_used')
    list_filter = ('is_active', 'created_at', 'last_used')
    search_fields = ('name', 'created_by__username')
    readonly_fields = ('key', 'created_at', 'last_used')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('API Key Information', {
            'fields': ('name', 'key', 'is_active')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'last_used'),
            'classes': ('collapse',)
        }),
    )
    
    def key_preview(self, obj):
        return f"{obj.key[:16]}..." if obj.key else "N/A"
    key_preview.short_description = 'API Key'
    
    def save_model(self, request, obj, form, change):
        if not change:  # If creating new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
