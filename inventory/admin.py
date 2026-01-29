from django.contrib import admin
from .models import Category, LabLocation, Device

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'device_count')
    search_fields = ('name', 'description')
    
    def device_count(self, obj):
        return obj.devices.count()
    device_count.short_description = 'Number of Devices'

@admin.register(LabLocation)
class LabLocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'room_number', 'device_count')
    search_fields = ('name', 'room_number')
    
    def device_count(self, obj):
        return obj.devices.count()
    device_count.short_description = 'Number of Devices'

@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'serial_number', 'category', 'status', 'condition', 'quantity', 'lab_location', 'last_seen')
    list_filter = ('status', 'condition', 'category', 'lab_location', 'purchase_date')
    search_fields = ('name', 'serial_number', 'rfid_qr_code')
    list_editable = ('status', 'condition')
    readonly_fields = ('last_seen',)
    date_hierarchy = 'purchase_date'
    ordering = ('-last_seen',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'category', 'serial_number', 'rfid_qr_code')
        }),
        ('Inventory Details', {
            'fields': ('quantity', 'status', 'condition', 'lab_location')
        }),
        ('Additional Info', {
            'fields': ('purchase_date', 'image', 'last_seen'),
            'classes': ('collapse',)
        }),
    )
