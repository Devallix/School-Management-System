"""URL configuration for the analytics application."""

from django.urls import path

from . import views

app_name = "analytics"

urlpatterns = [
    path("", views.AnalyticsIndexView.as_view(), name="index"),
    path("academic/", views.AcademicAnalyticsView.as_view(), name="academic"),
    path("attendance/", views.AttendanceAnalyticsView.as_view(), name="attendance"),
    path("finance/", views.FinanceAnalyticsView.as_view(), name="finance"),
    path("risk/", views.RiskListView.as_view(), name="risk_list"),
    path("risk/export/", views.risk_export, name="risk_export"),
    path("risk/assess/", views.RiskAssessmentView.as_view(), name="risk_assess"),
    path("risk/<int:pk>/", views.RiskDetailView.as_view(), name="risk_detail"),
]
