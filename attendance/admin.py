"""Admin registrations for the attendance application."""

from django.contrib import admin

from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("student", "class_room", "date", "term", "status", "recorded_by")
    list_filter = ("class_room", "term", "status", "date")
    search_fields = ("student__first_name", "student__last_name", "student__admission_number")
    date_hierarchy = "date"
