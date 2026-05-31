from django.contrib import admin
from events.models import Event, Enrollment, OTP, UserRole


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'location', 'starts_at', 'created_by', 'capacity']
    list_filter = ['language', 'location', 'starts_at']
    search_fields = ['title', 'description', 'location']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Event Information', {
            'fields': ('title', 'description', 'language', 'location')
        }),
        ('Schedule', {
            'fields': ('starts_at', 'ends_at')
        }),
        ('Capacity', {
            'fields': ('capacity',)
        }),
        ('Creator', {
            'fields': ('created_by',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['seeker', 'event', 'status', 'enrolled_at']
    list_filter = ['status', 'enrolled_at', 'event']
    search_fields = ['seeker__email', 'event__title']
    readonly_fields = ['enrolled_at', 'updated_at']
    fieldsets = (
        ('Enrollment', {
            'fields': ('event', 'seeker', 'status')
        }),
        ('Timestamps', {
            'fields': ('enrolled_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = ['email', 'is_verified', 'attempts', 'created_at', 'expires_at']
    list_filter = ['is_verified', 'created_at']
    search_fields = ['email']
    readonly_fields = ['created_at']
    fieldsets = (
        ('OTP Details', {
            'fields': ('email', 'otp', 'is_verified')
        }),
        ('Attempts', {
            'fields': ('attempts',)
        }),
        ('Expiry', {
            'fields': ('created_at', 'expires_at')
        }),
    )


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['user__email']
    readonly_fields = ['created_at']
