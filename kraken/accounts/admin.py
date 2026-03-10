from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import CustomerProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('account_number', 'user', 'city', 'postcode', 'created_at')
    search_fields = ('account_number', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('account_number', 'created_at', 'updated_at')
