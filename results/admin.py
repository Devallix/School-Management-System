"""Admin registrations for the results application."""

from django.contrib import admin

from .models import Examination, StudentResult


@admin.register(Examination)
class ExaminationAdmin(admin.ModelAdmin):
    list_display = ("name", "exam_type", "term", "academic_year", "start_date", "end_date")
    list_filter = ("term", "academic_year", "exam_type")
    search_fields = ("name",)


class StudentResultInline(admin.TabularInline):
    model = StudentResult
    extra = 0


@admin.register(StudentResult)
class StudentResultAdmin(admin.ModelAdmin):
    list_display = ("student", "examination", "subject", "class_room", "total_score", "grade")
    list_filter = ("examination", "class_room", "subject")
    search_fields = ("student__first_name", "student__last_name", "student__admission_number")
