"""URL configuration for the attendance application."""

from django.urls import path

from . import views

app_name = "attendance"

urlpatterns = [
    path("", views.AttendanceListView.as_view(), name="list"),
    path("take/", views.take_attendance, name="take"),
    path("take/<int:class_pk>/", views.take_attendance, name="take_class"),
    path("take/<int:class_pk>/<int:year>/<int:month>/<int:day>/", views.take_attendance, name="take_date"),
    path("students/<int:pk>/report/", views.StudentAttendanceReportView.as_view(), name="student_report"),
    path("export/", views.attendance_export, name="export"),
]
