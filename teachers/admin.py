"""Admin registrations for the teachers application."""

from django.contrib import admin

from .models import (
    DutyAssignment,
    DutyType,
    Teacher,
    TeacherClassAssignment,
    TeacherDocument,
    TeacherSubjectAssignment,
)


class TeacherClassAssignmentInline(admin.TabularInline):
    model = TeacherClassAssignment
    extra = 0


class TeacherSubjectAssignmentInline(admin.TabularInline):
    model = TeacherSubjectAssignment
    extra = 0


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("employee_number", "get_full_name", "gender", "qualification", "specialization", "is_active")
    search_fields = ("employee_number", "first_name", "last_name", "email")
    list_filter = ("gender", "is_active", "is_form_teacher")
    inlines = [TeacherClassAssignmentInline, TeacherSubjectAssignmentInline]


@admin.register(TeacherClassAssignment)
class TeacherClassAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "class_room", "academic_year", "is_form_teacher", "is_active")
    list_filter = ("academic_year",)


@admin.register(TeacherSubjectAssignment)
class TeacherSubjectAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "subject", "academic_year", "is_active")
    list_filter = ("academic_year",)


@admin.register(TeacherDocument)
class TeacherDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "teacher", "uploaded_by", "created_at")


@admin.register(DutyType)
class DutyTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "is_active")
    search_fields = ("name",)


@admin.register(DutyAssignment)
class DutyAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "day", "duty_type", "is_active")
    list_filter = ("day", "is_active")
