from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = (
        'email',
        'first_name',
        'last_name',
        'role',
        'vendor_approved',
        'is_staff',
        'is_active',
    )
    list_filter = ('role', 'vendor_approved', 'is_staff', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('email',)
    fieldsets = UserAdmin.fieldsets + (
        ('Marketplace profile', {
            'fields': ('age', 'phone', 'role', 'vendor_approved'),
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Marketplace profile', {
            'fields': ('email', 'first_name', 'last_name', 'age', 'phone', 'role'),
        }),
    )
