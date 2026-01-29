from django.contrib import admin
from django.utils import timezone
from .models import Request, Issuance

@admin.register(Request)
class RequestAdmin(admin.ModelAdmin):
    list_display = ('device', 'student', 'request_date', 'status', 'requested_quantity', 'processed_by')
    list_filter = ('status', 'request_date', 'processed_at')
    search_fields = ('device__name', 'student__username', 'device__serial_number')
    readonly_fields = ('request_date',)
    date_hierarchy = 'request_date'
    ordering = ('-request_date',)
    
    fieldsets = (
        ('Request Details', {
            'fields': ('device', 'student', 'requested_quantity', 'reason')
        }),
        ('Status', {
            'fields': ('status', 'admin_notes')
        }),
        ('Processing Info', {
            'fields': ('processed_by', 'processed_at', 'request_date'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['approve_requests', 'reject_requests']
    
    def approve_requests(self, request, queryset):
        updated = queryset.filter(status='pending').update(
            status='approved',
            processed_by=request.user,
            processed_at=timezone.now()
        )
        self.message_user(request, f'{updated} request(s) approved.')
    approve_requests.short_description = 'Approve selected requests'
    
    def reject_requests(self, request, queryset):
        updated = queryset.filter(status='pending').update(
            status='rejected',
            processed_by=request.user,
            processed_at=timezone.now()
        )
        self.message_user(request, f'{updated} request(s) rejected.')
    reject_requests.short_description = 'Reject selected requests'

@admin.register(Issuance)
class IssuanceAdmin(admin.ModelAdmin):
    list_display = ('device', 'issued_to', 'issued_by', 'issued_date', 'due_date', 'status', 'is_overdue_display')
    list_filter = ('status', 'issued_date', 'due_date', 'returned_date', 'condition_on_issue', 'return_condition')
    search_fields = ('device__name', 'issued_to__username', 'device__serial_number')
    readonly_fields = ('issued_date', 'is_overdue_display')
    date_hierarchy = 'issued_date'
    ordering = ('-issued_date',)
    
    fieldsets = (
        ('Issuance Details', {
            'fields': ('device', 'issued_to', 'issued_by', 'quantity_issued')
        }),
        ('Dates', {
            'fields': ('issued_date', 'due_date', 'returned_date')
        }),
        ('Status & Condition', {
            'fields': ('status', 'condition_on_issue', 'return_condition')
        }),
        ('Notes', {
            'fields': ('notes', 'return_notes'),
            'classes': ('collapse',)
        }),
    )
    
    def is_overdue_display(self, obj):
        return obj.is_overdue()
    is_overdue_display.boolean = True
    is_overdue_display.short_description = 'Overdue'
    
    actions = ['mark_as_returned']
    
    def mark_as_returned(self, request, queryset):
        updated = queryset.filter(status='active').update(
            status='returned',
            returned_date=timezone.now()
        )
        self.message_user(request, f'{updated} issuance(s) marked as returned.')
    mark_as_returned.short_description = 'Mark selected as returned'
