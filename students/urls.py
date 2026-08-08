"""URL configuration for the students application."""

from django.urls import path

from . import views

app_name = "students"

urlpatterns = [
    path("", views.StudentListView.as_view(), name="list"),
    path("add/", views.StudentCreateView.as_view(), name="add"),
    path("delete-all/", views.student_delete_all, name="student_delete_all"),
    path("<int:pk>/", views.StudentDetailView.as_view(), name="detail"),
    path("<int:pk>/subjects/add/", views.student_add_subject, name="student_add_subject"),
    path("<int:pk>/edit/", views.StudentUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.StudentDeleteView.as_view(), name="delete"),
    path("<int:pk>/toggle/", views.StudentToggleView.as_view(), name="toggle"),
    path("<int:pk>/guardian/attach/", views.student_attach_guardian, name="guardian_attach"),
    path("<int:pk>/enroll/", views.student_enroll, name="enroll"),
    path("<int:pk>/documents/upload/", views.student_document_upload, name="document_upload"),
    path("<int:pk>/documents/<int:document_pk>/download/", views.student_document_download, name="document_download"),
    path("export/", views.student_export, name="export"),
    path("enrollment/", views.student_enrollment, name="enrollment"),
    path("import/", views.student_import, name="import"),
    path("guardians/", views.GuardianListView.as_view(), name="guardian_list"),
    path("guardians/add/", views.GuardianCreateView.as_view(), name="guardian_add"),
    path("guardians/delete-all/", views.guardian_delete_all, name="guardian_delete_all"),
    path("guardians/<int:pk>/edit/", views.GuardianUpdateView.as_view(), name="guardian_edit"),
    path("guardians/<int:pk>/delete/", views.GuardianDeleteView.as_view(), name="guardian_delete"),
    path("guardians/<int:pk>/toggle/", views.GuardianToggleView.as_view(), name="guardian_toggle"),
    path("admissions/", views.AdmissionListView.as_view(), name="admission_list"),
    path("admissions/add/", views.AdmissionCreateView.as_view(), name="admission_add"),
    path("admissions/delete-all/", views.admission_delete_all, name="admission_delete_all"),
    path("admissions/<int:pk>/", views.AdmissionDetailView.as_view(), name="admission_detail"),
    path("admissions/<int:pk>/delete/", views.AdmissionDeleteView.as_view(), name="admission_delete"),
    path("admissions/<int:pk>/register/", views.admission_register, name="admission_register"),
    path("admissions/<int:pk>/<str:status>/", views.admission_update_status, name="admission_status"),
]
