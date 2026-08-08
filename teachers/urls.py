"""URL configuration for the teachers application."""

from django.urls import path

from . import views

app_name = "teachers"

urlpatterns = [
    path("", views.TeacherListView.as_view(), name="list"),
    path("add/", views.TeacherCreateView.as_view(), name="add"),
    path("export/", views.teacher_export, name="export"),
    path("delete-all/", views.teacher_delete_all, name="delete_all"),
    path("<int:pk>/", views.TeacherDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.TeacherUpdateView.as_view(), name="edit"),
    path("<int:pk>/toggle/", views.TeacherToggleView.as_view(), name="toggle"),
    path("<int:pk>/delete/", views.TeacherDeleteView.as_view(), name="delete"),
    path("<int:pk>/assign-class/", views.teacher_assign_class, name="assign_class"),
    path("<int:pk>/assign-subject/", views.teacher_assign_subject, name="assign_subject"),
    path("<int:pk>/documents/upload/", views.teacher_document_upload, name="document_upload"),
    path("<int:pk>/documents/<int:document_pk>/download/", views.teacher_document_download, name="document_download"),
    path("assignments/class/<int:pk>/delete/", views.class_assignment_delete, name="class_assignment_delete"),
    path("assignments/subject/<int:pk>/delete/", views.subject_assignment_delete, name="subject_assignment_delete"),
    path("duty-roster/", views.duty_roster, name="duty_roster"),
    path("duty-roster/add/", views.duty_add, name="duty_add"),
    path("duty-roster/add-type/", views.duty_type_add, name="duty_type_add"),
    path("duty-roster/delete/<int:pk>/", views.duty_delete, name="duty_delete"),
]
