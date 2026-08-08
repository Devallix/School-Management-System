"""Views for the results application."""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView

from academics.models import AcademicYear, ClassRoom, Subject, Term
from academics.services import get_current_term
from core.mixins import (
    EBSPermissionMixin,
    EBSMSCreateView,
    EBSMSDeleteView,
    EBSMSListView,
    EBSMSUpdateView,
    ToggleActiveView,
)
from core.services import export_csv_response
from reports.models import StudentReportRemark
from settings_app.models import SchoolProfile
from students.models import Student, StudentEnrollment

from .forms import (
    ExaminationForm,
    ResultEntryForm,
    ResultEntrySessionForm,
    ResultFilterForm,
)
from .models import Examination, StudentResult
from .services import class_rankings, class_term_performance, compute_grade, save_result, student_term_results


class ExaminationListView(EBSMSListView):
    """List of examinations (custom template for richer actions)."""

    model = Examination
    template_name = "results/examination_list.html"
    permission_required = "results.view_examination"
    search_fields = ("name", "term__name", "academic_year__name")
    module_name = "Examinations"
    add_url_name = "results:examination_add"
    extra_breadcrumbs = (("Results", None), ("Examinations", None),)
    paginate_by = 12


class ExaminationCreateView(EBSMSCreateView):
    model = Examination
    form_class = ExaminationForm
    template_name = "core/form.html"
    success_url = reverse_lazy("results:examination_list")
    module_name = "Examination"
    module_url_name = "results:examination_list"
    extra_breadcrumbs = (("Results", None), ("Examinations", None),)


class ExaminationUpdateView(EBSMSUpdateView):
    model = Examination
    form_class = ExaminationForm
    template_name = "core/form.html"
    success_url = reverse_lazy("results:examination_list")
    module_name = "Examination"
    module_url_name = "results:examination_list"
    extra_breadcrumbs = (("Results", None), ("Examinations", None),)


class ExaminationToggleView(ToggleActiveView):
    model = Examination
    module_name = "Examination"
    list_url_name = "results:examination_list"


class ExaminationDeleteView(EBSMSDeleteView):
    model = Examination
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("results:examination_list")
    permission_required = "results.delete_examination"
    module_name = "Examination"
    module_url_name = "results:examination_list"
    extra_breadcrumbs = (("Results", None), ("Examinations", None),)


class ResultListView(LoginRequiredMixin, EBSPermissionMixin, ListView):
    """Filterable list of individual results."""

    model = StudentResult
    template_name = "results/result_list.html"
    permission_required = "results.view_studentresult"
    context_object_name = "results"
    paginate_by = 25

    def get_queryset(self):
        form = ResultFilterForm(self.request.GET or None)
        qs = StudentResult.objects.select_related("student", "examination", "subject", "class_room").all()
        if form.is_valid():
            if form.cleaned_data["examination"]:
                qs = qs.filter(examination=form.cleaned_data["examination"])
            if form.cleaned_data["class_room"]:
                qs = qs.filter(class_room=form.cleaned_data["class_room"])
            if form.cleaned_data["subject"]:
                qs = qs.filter(subject=form.cleaned_data["subject"])
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = ResultFilterForm(self.request.GET or None)
        context["page_title"] = "Results"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Results", None)]
        return context


def record_results_session(request):
    """Choose examination, class, and subject before recording results."""
    form = ResultEntrySessionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        return redirect(
            "results:record",
            examination_pk=form.cleaned_data["examination"].pk,
            class_pk=form.cleaned_data["class_room"].pk,
            subject_pk=form.cleaned_data["subject"].pk,
        )
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Record Results",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Results", "results:list"),
                ("Record Results", None),
            ],
        },
    )


def record_results(request, class_pk=None, term_pk=None):
    """Record results for a class across all its subjects."""
    classes = ClassRoom.objects.select_related("level").all().order_by("level__name", "name")
    terms = Term.objects.select_related("academic_year").all().order_by("-academic_year__start_date", "start_date")
    current_term = get_current_term()

    selected_class = None
    selected_term = None
    students = []
    subjects = []
    existing_results = {}
    examination = None

    if request.method == "POST":
        class_pk = request.POST.get("class") or request.GET.get("class")
        term_pk = request.POST.get("term") or request.GET.get("term")
    else:
        class_pk = class_pk or request.GET.get("class")
        term_pk = term_pk or request.GET.get("term")

    if class_pk and term_pk:
        selected_class = get_object_or_404(ClassRoom, pk=class_pk)
        selected_term = get_object_or_404(Term, pk=term_pk)
        examination = Examination.objects.filter(term=selected_term).first()

        enrollments = list(
            StudentEnrollment.objects.filter(
                class_room=selected_class, is_current=True, is_active=True
            )
            .select_related("student")
            .order_by("student__last_name", "student__first_name")
        )
        students = [e.student for e in enrollments]
        subjects = list(selected_class.subjects.all().order_by("name"))

        if examination:
            for result in StudentResult.objects.filter(
                examination=examination, class_room=selected_class, subject__in=subjects
            ).select_related("subject"):
                student_key = str(result.student_id)
                subject_key = str(result.subject_id)
                existing_results.setdefault(student_key, {})[subject_key] = result

    if request.method == "POST" and selected_class and selected_term:
        if not examination:
            messages.error(request, "No examination found for the selected term. Create an examination first.")
        else:
            saved = 0
            for student in students:
                for subject in subjects:
                    class_score = request.POST.get(f"student_{student.pk}_subject_{subject.pk}_class_score", "").strip()
                    exam_score = request.POST.get(f"student_{student.pk}_subject_{subject.pk}_exam_score", "").strip()
                    if class_score or exam_score:
                        save_result(
                            student=student,
                            examination=examination,
                            subject=subject,
                            class_room=selected_class,
                            class_score=class_score or 0,
                            exam_score=exam_score or 0,
                            user=request.user,
                        )
                        saved += 1
            messages.success(request, f"Saved {saved} result(s).")
            return redirect(f"{request.path}?class={selected_class.pk}&term={selected_term.pk}")

    context = {
        "classes": classes,
        "terms": terms,
        "current_term": current_term,
        "selected_class": selected_class,
        "selected_term": selected_term,
        "students": students,
        "subjects": subjects,
        "existing_results": existing_results,
        "examination": examination,
        "page_title": "Record Results",
        "page_breadcrumbs": [
            ("Home", "dashboard:index"),
            ("Results", "results:list"),
            ("Record Results", None),
        ],
    }
    return render(request, "results/record_results.html", context)


def record_results_session(request):
    """Redirect to the new record results page."""
    return redirect("results:record")


def examination_results(request):
    """Display examination results for a selected class and term."""
    classes = ClassRoom.objects.select_related("level").all().order_by("level__name", "name")
    terms = Term.objects.select_related("academic_year").all().order_by("-academic_year__start_date", "start_date")
    current_term = get_current_term()

    selected_class = None
    selected_term = None
    students = []
    subjects = []
    results_data = {}
    student_totals = {}
    examination = None

    if request.method == "POST":
        class_pk = request.POST.get("class")
        term_pk = request.POST.get("term")
    else:
        class_pk = request.GET.get("class")
        term_pk = request.GET.get("term")

    if class_pk and term_pk:
        selected_class = get_object_or_404(ClassRoom, pk=class_pk)
        selected_term = get_object_or_404(Term, pk=term_pk)
        examination = Examination.objects.filter(term=selected_term).first()

        enrollments = list(
            StudentEnrollment.objects.filter(
                class_room=selected_class, is_current=True, is_active=True
            )
            .select_related("student")
            .order_by("student__last_name", "student__first_name")
        )
        students = [e.student for e in enrollments]
        subjects = list(selected_class.subjects.all().order_by("name"))

        if examination:
            for result in StudentResult.objects.filter(
                examination=examination, class_room=selected_class, subject__in=subjects
            ).select_related("subject"):
                student_key = str(result.student_id)
                subject_key = str(result.subject_id)
                results_data.setdefault(student_key, {})[subject_key] = result

    context = {
        "classes": classes,
        "terms": terms,
        "current_term": current_term,
        "selected_class": selected_class,
        "selected_term": selected_term,
        "students": students,
        "subjects": subjects,
        "results_data": results_data,
        "page_title": "Examination Results",
        "page_breadcrumbs": [
            ("Home", "dashboard:index"),
            ("Results", "results:list"),
            ("Examination Results", None),
        ],
    }
    return render(request, "results/examination_results.html", context)


def class_sheet(request, examination_pk, class_pk):
    """Show per-subject and aggregate results sheet for an exam and class."""
    examination = get_object_or_404(Examination, pk=examination_pk)
    class_room = get_object_or_404(ClassRoom, pk=class_pk)
    subjects = list(
        StudentResult.objects.filter(class_room=class_room, examination=examination)
        .values_list("subject__name", flat=True)
        .distinct()
        .order_by("subject__name")
    )
    students = list(
        StudentResult.objects.filter(class_room=class_room, examination=examination)
        .values_list("student_id", "student__first_name", "student__last_name", "student__admission_number")
        .distinct()
        .order_by("student__last_name", "student__first_name")
    )
    rows = []
    for student_id, first_name, last_name, admission_number in students:
        scores = {
            r.subject.name: r
            for r in StudentResult.objects.filter(class_room=class_room, examination=examination, student_id=student_id)
            .select_related("subject")
        }
        total = round(sum(s.total_score for s in scores.values()), 2)
        rows.append(
            {
                "student_id": student_id,
                "name": f"{first_name} {last_name}".strip(),
                "admission_number": admission_number,
                "scores": scores,
                "total": total,
            }
        )
    rows.sort(key=lambda r: r["total"], reverse=True)
    for index, row in enumerate(rows, start=1):
        row["position"] = index
    return render(
        request,
        "results/class_sheet.html",
        {
            "examination": examination,
            "class_room": class_room,
            "subjects": subjects,
            "rows": rows,
            "page_title": f"Class Sheet - {class_room}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Results", "results:list"),
                ("Examinations", "results:examination_list"),
                (examination.name, None),
            ],
        },
    )


def student_report(request, student_pk, term_pk=None):
    """Full term report card for a single student."""
    student = get_object_or_404(Student, pk=student_pk)
    if term_pk:
        term = get_object_or_404(Term, pk=term_pk)
    else:
        term = Term.objects.filter(is_current=True).first()
    rows, average = student_term_results(student, term) if term else ([], 0.0)
    class_room = student.current_class()
    academic_year = term.academic_year if term else None

    for row in rows:
        grade, remark = compute_grade(Decimal(str(row["avg_score"])))
        row["grade"] = grade
        row["remark"] = remark

    teacher_remark = ""
    principal_remark = ""
    if class_room and academic_year:
        report_remark = StudentReportRemark.objects.filter(
            student=student, class_room=class_room, academic_year=academic_year
        ).first()
        teacher_remark = report_remark.teacher_remark if report_remark else ""
        principal_remark = report_remark.headmaster_remark if report_remark else ""

    return render(
        request,
        "results/student_report.html",
        {
            "profile": SchoolProfile.get(),
            "student": student,
            "term": term,
            "academic_year": academic_year,
            "rows": rows,
            "average": average,
            "class_room": class_room,
            "teacher_remark": teacher_remark,
            "principal_remark": principal_remark,
            "page_title": f"Report Card - {student.get_full_name}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Results", "results:list"),
                (student.get_full_name, None),
            ],
        },
    )


def results_export(request):
    """Export results as CSV."""
    qs = StudentResult.objects.select_related("student", "examination", "subject", "class_room")
    rows = [
        [
            r.student.admission_number,
            r.student.get_full_name,
            r.examination,
            r.class_room,
            r.subject.name,
            r.class_score,
            r.exam_score,
            r.total_score,
            r.grade,
        ]
        for r in qs
    ]
    return export_csv_response(
        "results.csv",
        ["Admission No", "Student", "Examination", "Class", "Subject", "Class Score", "Exam Score", "Total", "Grade"],
        rows,
    )
