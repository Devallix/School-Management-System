"""URL configuration for the results application."""

from django.urls import path

from . import views

app_name = "results"

urlpatterns = [
    path("", views.ResultListView.as_view(), name="list"),
    path("export/", views.results_export, name="export"),
    path("examinations/", views.ExaminationListView.as_view(), name="examination_list"),
    path("examinations/add/", views.ExaminationCreateView.as_view(), name="examination_add"),
    path("examinations/<int:pk>/edit/", views.ExaminationUpdateView.as_view(), name="examination_edit"),
    path("examinations/<int:pk>/toggle/", views.ExaminationToggleView.as_view(), name="examination_toggle"),
    path("examinations/<int:pk>/delete/", views.ExaminationDeleteView.as_view(), name="examination_delete"),
    path("record/", views.record_results, name="record_session"),
    path("record/", views.record_results, name="record"),
    path("examination-results/", views.examination_results, name="examination_results"),
    path("class-sheet/<int:examination_pk>/<int:class_pk>/", views.class_sheet, name="class_sheet"),
    path("students/<int:student_pk>/report/", views.student_report, name="student_report"),
    path("students/<int:student_pk>/report/<int:term_pk>/", views.student_report, name="student_report_term"),
]
