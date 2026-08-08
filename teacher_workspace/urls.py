"""URL configuration for the teacher workspace application."""

from django.urls import path

from . import views

app_name = "teacher_workspace"

urlpatterns = [
    path("", views.TeacherDashboardView.as_view(), name="index"),
    path("teacher/<int:pk>/", views.TeacherWorkspaceDetailView.as_view(), name="teacher_detail"),
    path("classes/<int:pk>/roster/", views.ClassRosterView.as_view(), name="class_roster"),
]
