"""Views for the academics application."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from core.mixins import (
    EBSMSCreateView,
    EBSMSDeleteView,
    EBSMSListView,
    EBSMSUpdateView,
    ToggleActiveView,
)
from core.models import AuditLog

from .forms import (
    AcademicYearForm,
    ClassRoomForm,
    SchoolLevelForm,
    SubjectForm,
    TermForm,
)
from .models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term


class AcademicYearListView(EBSMSListView):
    model = AcademicYear
    template_name = "core/list.html"
    permission_required = "academics.view_academicyear"
    search_fields = ("name",)
    module_name = "Academic Years"
    add_url_name = "academics:year_add"
    columns = (
        ("Year", "name"),
        ("Start", "start_date"),
        ("End", "end_date"),
        ("Current", "is_current"),
    )
    row_urls = {"edit": "academics:year_edit", "delete": "academics:year_delete"}
    extra_breadcrumbs = (("Academics", None),)


class AcademicYearCreateView(EBSMSCreateView):
    model = AcademicYear
    form_class = AcademicYearForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:year_list")
    module_name = "Academic Year"
    module_url_name = "academics:year_list"
    extra_breadcrumbs = (("Academics", None),)


class AcademicYearUpdateView(EBSMSUpdateView):
    model = AcademicYear
    form_class = AcademicYearForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:year_list")
    module_name = "Academic Year"
    module_url_name = "academics:year_list"
    extra_breadcrumbs = (("Academics", None),)


class AcademicYearToggleView(ToggleActiveView):
    model = AcademicYear
    module_name = "Academic Year"
    list_url_name = "academics:year_list"


class AcademicYearDeleteView(EBSMSDeleteView):
    model = AcademicYear
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("academics:year_list")
    permission_required = "academics.delete_academicyear"
    module_name = "Academic Year"
    module_url_name = "academics:year_list"
    extra_breadcrumbs = (("Academics", None),)


class TermListView(EBSMSListView):
    model = Term
    template_name = "core/list.html"
    permission_required = "academics.view_term"
    search_fields = ("name", "academic_year__name")
    filter_choices = {
        "academic_year": [("", "All")]
    }
    module_name = "Terms"
    add_url_name = "academics:term_add"
    delete_all_url_name = "academics:term_delete_all"
    columns = (
        ("Year", "academic_year"),
        ("Term", "name"),
        ("Start", "start_date"),
        ("End", "end_date"),
        ("Current", "is_current"),
    )
    row_urls = {"edit": "academics:term_edit", "delete": "academics:term_delete"}
    extra_breadcrumbs = (("Academics", None),)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_choices"] = {
            "academic_year": [(y.pk, y.name) for y in AcademicYear.objects.all()]
        }
        return context


class TermCreateView(EBSMSCreateView):
    model = Term
    form_class = TermForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:term_list")
    module_name = "Term"
    module_url_name = "academics:term_list"
    extra_breadcrumbs = (("Academics", None),)


class TermUpdateView(EBSMSUpdateView):
    model = Term
    form_class = TermForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:term_list")
    module_name = "Term"
    module_url_name = "academics:term_list"
    extra_breadcrumbs = (("Academics", None),)


class TermToggleView(ToggleActiveView):
    model = Term
    module_name = "Term"
    list_url_name = "academics:term_list"


class TermDeleteView(EBSMSDeleteView):
    model = Term
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("academics:term_list")
    permission_required = "academics.delete_term"
    module_name = "Term"
    module_url_name = "academics:term_list"
    extra_breadcrumbs = (("Academics", None),)


class SchoolLevelListView(EBSMSListView):
    model = SchoolLevel
    template_name = "core/list.html"
    permission_required = "academics.view_schoollevel"
    search_fields = ("name", "code")
    module_name = "School Levels"
    add_url_name = "academics:level_add"
    columns = (
        ("Code", "code"),
        ("Name", "name"),
        ("Next Level", "next_level"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "academics:level_edit", "delete": "academics:level_delete"}
    delete_all_url_name = "academics:level_delete_all"
    extra_breadcrumbs = (("Academics", None),)


class SchoolLevelCreateView(EBSMSCreateView):
    model = SchoolLevel
    form_class = SchoolLevelForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:level_list")
    module_name = "School Level"
    module_url_name = "academics:level_list"
    extra_breadcrumbs = (("Academics", None),)


class SchoolLevelUpdateView(EBSMSUpdateView):
    model = SchoolLevel
    form_class = SchoolLevelForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:level_list")
    module_name = "School Level"
    module_url_name = "academics:level_list"
    extra_breadcrumbs = (("Academics", None),)


class SchoolLevelToggleView(ToggleActiveView):
    model = SchoolLevel
    module_name = "School Level"
    list_url_name = "academics:level_list"


class SchoolLevelDeleteView(EBSMSDeleteView):
    model = SchoolLevel
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("academics:level_list")
    permission_required = "academics.delete_schoollevel"
    module_name = "School Level"
    module_url_name = "academics:level_list"
    extra_breadcrumbs = (("Academics", None),)


class ClassRoomListView(EBSMSListView):
    model = ClassRoom
    template_name = "core/list.html"
    permission_required = "academics.view_classroom"
    search_fields = ("name", "code", "level__name")
    filter_choices = {
        "level": [("", "All")]
    }
    module_name = "Classes"
    add_url_name = "academics:class_add"
    delete_all_url_name = "academics:class_delete_all"
    columns = (
        ("Code", "code"),
        ("Class", "name"),
        ("Level", "level"),
        ("Assigned Subjects", "subject_names"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "academics:class_edit", "delete": "academics:class_delete"}
    extra_breadcrumbs = (("Academics", None),)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_choices"] = {
            "level": [(l.pk, l.name) for l in SchoolLevel.objects.all()]
        }
        return context


class ClassRoomCreateView(EBSMSCreateView):
    model = ClassRoom
    form_class = ClassRoomForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:class_list")
    module_name = "Class"
    module_url_name = "academics:class_list"
    extra_breadcrumbs = (("Academics", None),)


class ClassRoomUpdateView(EBSMSUpdateView):
    model = ClassRoom
    form_class = ClassRoomForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:class_list")
    module_name = "Class"
    module_url_name = "academics:class_list"
    extra_breadcrumbs = (("Academics", None),)


class ClassRoomToggleView(ToggleActiveView):
    model = ClassRoom
    module_name = "Class"
    list_url_name = "academics:class_list"


class ClassRoomDeleteView(EBSMSDeleteView):
    model = ClassRoom
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("academics:class_list")
    permission_required = "academics.delete_classroom"
    module_name = "Class"
    module_url_name = "academics:class_list"
    extra_breadcrumbs = (("Academics", None),)


class SubjectListView(EBSMSListView):
    model = Subject
    template_name = "core/list.html"
    permission_required = "academics.view_subject"
    search_fields = ("name", "code")
    module_name = "Subjects"
    add_url_name = "academics:subject_add"
    columns = (
        ("Code", "code"),
        ("Subject", "name"),
        ("Core", "is_core"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "academics:subject_edit", "delete": "academics:subject_delete"}
    delete_all_url_name = "academics:subject_delete_all"
    extra_breadcrumbs = (("Academics", None),)


class SubjectCreateView(EBSMSCreateView):
    model = Subject
    form_class = SubjectForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:subject_list")
    module_name = "Subject"
    module_url_name = "academics:subject_list"
    extra_breadcrumbs = (("Academics", None),)


class SubjectUpdateView(EBSMSUpdateView):
    model = Subject
    form_class = SubjectForm
    template_name = "core/form.html"
    success_url = reverse_lazy("academics:subject_list")
    module_name = "Subject"
    module_url_name = "academics:subject_list"
    extra_breadcrumbs = (("Academics", None),)


class SubjectToggleView(ToggleActiveView):
    model = Subject
    module_name = "Subject"
    list_url_name = "academics:subject_list"


class SubjectDeleteView(EBSMSDeleteView):
    model = Subject
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("academics:subject_list")
    permission_required = "academics.delete_subject"
    module_name = "Subject"
    module_url_name = "academics:subject_list"
    extra_breadcrumbs = (("Academics", None),)


@login_required
def term_delete_all(request):
    """Delete every term after confirmation."""
    terms = Term.objects.all()
    count = terms.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=Term.__name__,
                description=f"Deleted all {count} terms.",
            )
            terms.delete()
            messages.success(request, f"All {count} terms deleted.")
        else:
            messages.info(request, "There are no terms to delete.")
        return redirect("academics:term_list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all terms",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Terms", "academics:term_list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "academics:term_list",
        },
    )


@login_required
def classroom_delete_all(request):
    """Delete every class after confirmation."""
    classes = ClassRoom.objects.all()
    count = classes.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=ClassRoom.__name__,
                description=f"Deleted all {count} classes.",
            )
            classes.delete()
            messages.success(request, f"All {count} classes deleted.")
        else:
            messages.info(request, "There are no classes to delete.")
        return redirect("academics:class_list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all classes",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Classes", "academics:class_list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "academics:class_list",
        },
    )


@login_required
def subject_delete_all(request):
    """Delete every subject after confirmation."""
    subjects = Subject.objects.all()
    count = subjects.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=Subject.__name__,
                description=f"Deleted all {count} subjects.",
            )
            subjects.delete()
            messages.success(request, f"All {count} subjects deleted.")
        else:
            messages.info(request, "There are no subjects to delete.")
        return redirect("academics:subject_list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all subjects",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Subjects", "academics:subject_list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "academics:subject_list",
        },
    )


@login_required
def schoollevel_delete_all(request):
    """Delete every school level after confirmation."""
    levels = SchoolLevel.objects.all()
    count = levels.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=SchoolLevel.__name__,
                description=f"Deleted all {count} school levels.",
            )
            levels.delete()
            messages.success(request, f"All {count} school levels deleted.")
        else:
            messages.info(request, "There are no school levels to delete.")
        return redirect("academics:level_list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all school levels",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("School Levels", "academics:level_list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "academics:level_list",
        },
    )
