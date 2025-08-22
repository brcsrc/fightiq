from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from rest_framework.authtoken.models import Token

User = get_user_model()

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("id", "username", "email", "is_active", "is_staff", "date_joined")
    search_fields = ("username", "email")
    ordering = ("id",)

@admin.register(Token)
class TokenAdmin(admin.ModelAdmin):
    list_display = ("key", "user")
    search_fields = ("key", "user__username", "user__email")
