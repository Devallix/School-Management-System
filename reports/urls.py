"""URL configuration for the reports application."""

from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportIndexView.as_view(), name="index"),
    path("enrollment/", views.enrollment_report, name="enrollment"),
    path("attendance/", views.attendance_report, name="attendance"),
    path("directory/", views.directory_report, name="directory"),
    path("term-results/", views.term_wise_results, name="term_wise_results"),
    path("cumulative/<int:student_pk>/<int:class_pk>/<int:year_pk>/", views.cumulative_report, name="cumulative_report"),
    path("save-remarks/", views.save_report_remarks, name="save_remarks"),
]
