"""Admin registrations for the students application."""

from django.contrib import admin

from .models import (
    AdmissionApplication,
    Guardian,
    Student,
    StudentDocument,
    StudentEnrollment,
    StudentGuardian,
)


class StudentGuardianInline(admin.TabularInline):
    model = StudentGuardian
    extra = 0


class StudentEnrollmentInline(admin.TabularInline):
    model = StudentEnrollment
    extra = 0


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("admission_number", "get_full_name", "gender", "get_current_class", "is_active")
    search_fields = ("admission_number", "first_name", "last_name")
    list_filter = ("gender", "is_active")
    inlines = [StudentGuardianInline, StudentEnrollmentInline]

    @admin.display(description="Class")
    def get_current_class(self, obj):
        enrollment = obj.get_current_enrollment()
        return enrollment.class_room if enrollment else "—"


@admin.register(Guardian)
class GuardianAdmin(admin.ModelAdmin):
    list_display = ("get_full_name", "phone_number", "email", "is_active")
    search_fields = ("first_name", "last_name", "phone_number")


@admin.register(StudentGuardian)
class StudentGuardianAdmin(admin.ModelAdmin):
    list_display = ("student", "guardian", "relationship", "is_primary")


@admin.register(AdmissionApplication)
class AdmissionApplicationAdmin(admin.ModelAdmin):
    list_display = ("get_full_name", "requested_class", "status", "applied_on")
    list_filter = ("status",)
    search_fields = ("first_name", "last_name", "applicant_number")


@admin.register(StudentEnrollment)
class StudentEnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "class_room", "academic_year", "term", "is_current", "is_active")


@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "uploaded_by", "created_at")
