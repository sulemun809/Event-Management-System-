from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Department, EwingMember, HOD, SocietyMember


@admin.register(SocietyMember)
class SocietyMemberAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Portal role", {"fields": ("role", "department")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Portal role", {"fields": ("role", "department")}),)
    list_display = ("username", "email", "role", "department", "is_staff", "is_active")
    list_filter = ("role", "department", "is_staff", "is_active")


@admin.register(HOD)
class HODAdmin(admin.ModelAdmin):
    list_display = ("name", "user")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "hod")


@admin.register(EwingMember)
class EwingMemberAdmin(admin.ModelAdmin):
    list_display = ("display_name", "user")
