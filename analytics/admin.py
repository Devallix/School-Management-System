"""Admin configuration for the analytics application."""

from django.contrib import admin

from .models import StudentRiskFlag


@admin.register(StudentRiskFlag)
class StudentRiskFlagAdmin(admin.ModelAdmin):
    list_display = ("student", "academic_year", "level", "attendance_rate", "average_score", "assessed_on")
    list_filter = ("level", "academic_year", "is_active")
    search_fields = ("student__first_name", "student__last_name", "student__admission_number")
