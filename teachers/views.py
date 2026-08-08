"""Views for the teachers application."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import DetailView

from core.mixins import EBSMSCreateView, EBSMSDeleteView, EBSMSListView, EBSMSUpdateView, ToggleActiveView
from core.models import AuditLog
from core.services import export_csv_response

from .forms import (
    DutyAssignmentForm,
    DutyTypeForm,
    TeacherClassAssignmentForm,
    TeacherDocumentForm,
    TeacherForm,
    TeacherSubjectAssignmentForm,
)
from .models import (
    DutyAssignment,
    DutyType,
    Teacher,
    TeacherClassAssignment,
    TeacherDocument,
    TeacherSubjectAssignment,
)
from .services import assign_class, assign_subject

CSV_HEADERS = [
    "Employee No",
    "First Name",
    "Last Name",
    "Gender",
    "Qualification",
    "Specialization",
    "Phone",
    "Email",
    "Date of Employment",
]


class TeacherListView(EBSMSListView):
    model = Teacher
    template_name = "teachers/teacher_list.html"
    permission_required = "teachers.view_teacher"
    search_fields = ("first_name", "last_name", "employee_number", "email")
    filter_choices = {"gender": Teacher.Gender.choices}
    module_name = "Teachers"
    add_url_name = "teachers:add"
    delete_all_url_name = "teachers:delete_all"
    extra_breadcrumbs = (("Teachers", None),)
    paginate_by = 15


class TeacherCreateView(EBSMSCreateView):
    model = Teacher
    form_class = TeacherForm
    template_name = "core/form.html"
    success_url = reverse_lazy("teachers:list")
    module_name = "Teacher"
    module_url_name = "teachers:list"
    extra_breadcrumbs = (("Teachers", None),)


class TeacherUpdateView(EBSMSUpdateView):
    model = Teacher
    form_class = TeacherForm
    template_name = "core/form.html"
    module_name = "Teacher"
    module_url_name = "teachers:list"
    extra_breadcrumbs = (("Teachers", None),)

    def get_success_url(self):
        return reverse_lazy("teachers:detail", kwargs={"pk": self.object.pk})


class TeacherDetailView(LoginRequiredMixin, DetailView):
    model = Teacher
    template_name = "teachers/teacher_detail.html"
    context_object_name = "teacher"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        teacher = self.object
        context["page_title"] = teacher.get_full_name
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Teachers", "teachers:list"),
            (teacher.get_full_name, None),
        ]
        context["class_assignments"] = teacher.class_assignments.select_related("class_room", "academic_year").all()
        context["subject_assignments"] = teacher.subject_assignments.select_related("subject", "academic_year").all()
        context["documents"] = teacher.documents.all()
        return context


class TeacherToggleView(ToggleActiveView):
    model = Teacher
    module_name = "Teacher"
    list_url_name = "teachers:list"


class TeacherDeleteView(EBSMSDeleteView):
    model = Teacher
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("teachers:list")
    module_name = "Teacher"
    module_url_name = "teachers:list"
    extra_breadcrumbs = (("Teachers", None),)


@login_required
def teacher_delete_all(request):
    """Delete every teacher after confirmation."""
    teachers = Teacher.objects.all()
    count = teachers.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=Teacher.__name__,
                description=f"Deleted all {count} teachers.",
            )
            teachers.delete()
            messages.success(request, f"All {count} teachers deleted.")
        else:
            messages.info(request, "There are no teachers to delete.")
        return redirect("teachers:list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all teachers",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Teachers", "teachers:list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "teachers:list",
        },
    )


def teacher_export(request):
    """Export the teacher list as a CSV file."""
    rows = [
        [
            t.employee_number,
            t.first_name,
            t.last_name,
            t.get_gender_display() if t.gender else "",
            t.qualification,
            t.specialization,
            t.phone_number,
            t.email,
            t.date_of_employment,
        ]
        for t in Teacher.objects.all()
    ]
    return export_csv_response("teachers.csv", CSV_HEADERS, rows)


def teacher_assign_class(request, pk):
    """Assign a teacher to a class for an academic year."""
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherClassAssignmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            assign_class(teacher, form.cleaned_data["class_room"], form.cleaned_data["academic_year"], form.cleaned_data["is_form_teacher"])
            messages.success(request, "Class assignment created.")
        except Exception as exc:
            messages.error(request, str(exc))
        return redirect("teachers:detail", pk=teacher.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": f"Assign Class - {teacher.get_full_name}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Teachers", "teachers:list"),
                (teacher.get_full_name, "teachers:detail"),
                ("Assign Class", None),
            ],
        },
    )


def teacher_assign_subject(request, pk):
    """Assign a teacher to teach one or more subjects."""
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherSubjectAssignmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        assigned = 0
        errors = []
        for subject in form.cleaned_data["subject"]:
            try:
                assign_subject(teacher, subject, form.cleaned_data["academic_year"])
                assigned += 1
            except Exception as exc:
                errors.append(str(exc))
        if assigned:
            messages.success(request, f"Subject assignment created for {assigned} subject(s).")
        for error in errors:
            messages.error(request, error)
        return redirect("teachers:detail", pk=teacher.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": f"Assign Subject - {teacher.get_full_name}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Teachers", "teachers:list"),
                (teacher.get_full_name, "teachers:detail"),
                ("Assign Subject", None),
            ],
        },
    )


def teacher_document_upload(request, pk):
    """Upload a document for a teacher."""
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.instance.teacher = teacher
        form.instance.uploaded_by = request.user
        form.save()
        messages.success(request, "Document uploaded.")
        return redirect("teachers:detail", pk=teacher.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Upload Document",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Teachers", "teachers:list"),
                (teacher.get_full_name, "teachers:detail"),
                ("Upload Document", None),
            ],
        },
    )


def teacher_document_download(request, pk, document_pk):
    """Serve a teacher document for download."""
    document = get_object_or_404(TeacherDocument, pk=document_pk, teacher_id=pk)
    return redirect(document.document.url)


def class_assignment_delete(request, pk):
    """Remove a class assignment."""
    assignment = get_object_or_404(TeacherClassAssignment, pk=pk)
    teacher_pk = assignment.teacher_id
    assignment.delete()
    messages.success(request, "Class assignment removed.")
    return redirect("teachers:detail", pk=teacher_pk)


def subject_assignment_delete(request, pk):
    """Remove a subject assignment."""
    assignment = get_object_or_404(TeacherSubjectAssignment, pk=pk)
    teacher_pk = assignment.teacher_id
    assignment.delete()
    messages.success(request, "Subject assignment removed.")
    return redirect("teachers:detail", pk=teacher_pk)


def _duty_roster_context(*, assignment_form=None, duty_type_form=None):
    """Shared context for the duty roster timetable page."""
    teachers = Teacher.objects.filter(is_active=True).order_by("last_name", "first_name")
    assignments = DutyAssignment.objects.select_related("teacher", "duty_type").filter(
        is_active=True
    )
    by_teacher_day = {}
    for assignment in assignments:
        by_teacher_day.setdefault(assignment.teacher_id, {}).setdefault(assignment.day, []).append(
            assignment
        )
    return {
        "teachers": teachers,
        "by_teacher_day": by_teacher_day,
        "days": DutyAssignment.Day.choices,
        "assignment_form": assignment_form or DutyAssignmentForm(),
        "duty_type_form": duty_type_form or DutyTypeForm(),
        "page_title": "Duty Roster",
        "page_breadcrumbs": [
            ("Home", "dashboard:index"),
            ("Teachers", "teachers:list"),
            ("Duty Roster", None),
        ],
    }


@login_required
@permission_required("teachers.view_teacher", raise_exception=True)
def duty_roster(request):
    """Show the weekly duty timetable for all teachers."""
    return render(request, "teachers/duty_roster.html", _duty_roster_context())


@login_required
@permission_required("teachers.add_teacher", raise_exception=True)
def duty_add(request):
    """Assign a duty type to a teacher on a day of the week."""
    form = DutyAssignmentForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Duty assigned to teacher.")
        return redirect("teachers:duty_roster")
    return render(
        request,
        "teachers/duty_roster.html",
        _duty_roster_context(assignment_form=form),
    )


@login_required
@permission_required("teachers.add_teacher", raise_exception=True)
def duty_type_add(request):
    """Create a new duty type available in the duty roster."""
    form = DutyTypeForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, f"Duty '{form.instance.name}' added.")
        return redirect("teachers:duty_roster")
    return render(
        request,
        "teachers/duty_roster.html",
        _duty_roster_context(duty_type_form=form),
    )


@login_required
@permission_required("teachers.delete_teacher", raise_exception=True)
def duty_delete(request, pk):
    """Remove a duty assignment from the roster."""
    assignment = get_object_or_404(DutyAssignment, pk=pk)
    assignment.archive()
    messages.success(request, "Duty assignment removed.")
    return redirect("teachers:duty_roster")
