"""URL configuration for the academics application."""

from django.urls import path

from . import views

app_name = "academics"

urlpatterns = [
    path("years/", views.AcademicYearListView.as_view(), name="year_list"),
    path("years/add/", views.AcademicYearCreateView.as_view(), name="year_add"),
    path("years/<int:pk>/edit/", views.AcademicYearUpdateView.as_view(), name="year_edit"),
    path("years/<int:pk>/toggle/", views.AcademicYearToggleView.as_view(), name="year_toggle"),
    path("years/<int:pk>/delete/", views.AcademicYearDeleteView.as_view(), name="year_delete"),
    path("terms/", views.TermListView.as_view(), name="term_list"),
    path("terms/add/", views.TermCreateView.as_view(), name="term_add"),
    path("terms/<int:pk>/edit/", views.TermUpdateView.as_view(), name="term_edit"),
    path("terms/<int:pk>/toggle/", views.TermToggleView.as_view(), name="term_toggle"),
    path("terms/<int:pk>/delete/", views.TermDeleteView.as_view(), name="term_delete"),
    path("terms/delete-all/", views.term_delete_all, name="term_delete_all"),
    path("levels/", views.SchoolLevelListView.as_view(), name="level_list"),
    path("levels/add/", views.SchoolLevelCreateView.as_view(), name="level_add"),
    path("levels/<int:pk>/edit/", views.SchoolLevelUpdateView.as_view(), name="level_edit"),
    path("levels/<int:pk>/toggle/", views.SchoolLevelToggleView.as_view(), name="level_toggle"),
    path("levels/<int:pk>/delete/", views.SchoolLevelDeleteView.as_view(), name="level_delete"),
    path("levels/delete-all/", views.schoollevel_delete_all, name="level_delete_all"),
    path("classes/", views.ClassRoomListView.as_view(), name="class_list"),
    path("classes/add/", views.ClassRoomCreateView.as_view(), name="class_add"),
    path("classes/<int:pk>/edit/", views.ClassRoomUpdateView.as_view(), name="class_edit"),
    path("classes/<int:pk>/toggle/", views.ClassRoomToggleView.as_view(), name="class_toggle"),
    path("classes/<int:pk>/delete/", views.ClassRoomDeleteView.as_view(), name="class_delete"),
    path("classes/delete-all/", views.classroom_delete_all, name="class_delete_all"),
    path("subjects/", views.SubjectListView.as_view(), name="subject_list"),
    path("subjects/add/", views.SubjectCreateView.as_view(), name="subject_add"),
    path("subjects/<int:pk>/edit/", views.SubjectUpdateView.as_view(), name="subject_edit"),
    path("subjects/<int:pk>/toggle/", views.SubjectToggleView.as_view(), name="subject_toggle"),
    path("subjects/<int:pk>/delete/", views.SubjectDeleteView.as_view(), name="subject_delete"),
    path("subjects/delete-all/", views.subject_delete_all, name="subject_delete_all"),
]
