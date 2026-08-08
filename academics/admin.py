"""Admin registrations for the academics application."""

from django.contrib import admin

from .models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_current", "is_active")
    list_filter = ("is_current", "is_active")


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ("name", "academic_year", "start_date", "end_date", "is_current", "is_active")
    list_filter = ("academic_year", "is_current", "is_active")


@admin.register(SchoolLevel)
class SchoolLevelAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "next_level", "is_active")
    search_fields = ("name", "code")


@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "level", "is_active")
    list_filter = ("level", "is_active")
    search_fields = ("name", "code")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_core", "is_active")
    search_fields = ("name", "code")
