"""Views for the reports application."""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.generic import TemplateView

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term
from attendance.models import AttendanceRecord
from attendance.services import attendance_summary
from core.services import export_csv_response
from results.models import Examination, StudentResult
from results.services import compute_grade
from settings_app.models import SchoolProfile
from students.models import Student, StudentEnrollment

from .forms import ClassTermReportForm, TermResultReportForm, YearLevelReportForm
from .models import StudentReportRemark

REPORTS = (
    {
        "name": "Enrollment Report",
        "description": "Student headcount per class by gender for an academic year.",
        "icon": "fa-users",
        "url_name": "reports:enrollment",
    },
    {
        "name": "Attendance Report",
        "description": "Per-student attendance summary with rates for a class and term.",
        "icon": "fa-calendar-check",
        "url_name": "reports:attendance",
    },
    {
        "name": "Terminal Reports",
        "description": "Student scores across First, Second, and Third terms for a class.",
        "icon": "fa-table",
        "url_name": "reports:term_wise_results",
    },
    {
        "name": "Student Directory",
        "description": "A printable list of all registered students.",
        "icon": "fa-address-book",
        "url_name": "reports:directory",
    },
)


class ReportIndexView(LoginRequiredMixin, TemplateView):
    template_name = "reports/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["reports"] = REPORTS
        context["page_title"] = "Reports"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Reports", None)]
        return context


def enrollment_report(request):
    """Class-wise enrollment counts with gender breakdown."""
    form = YearLevelReportForm(request.GET or None)
    year = AcademicYear.objects.filter(is_current=True).first()
    if form.is_valid():
        year = form.cleaned_data["academic_year"] or year
    level = form.cleaned_data.get("level") if form.is_valid() else None

    classes = ClassRoom.objects.select_related("level").filter(is_active=True)
    if level:
        classes = classes.filter(level=level)
    rows = []
    for class_room in classes.order_by("level__code", "name"):
        enrollments = StudentEnrollment.objects.filter(class_room=class_room, academic_year=year, is_active=True)
        male = enrollments.filter(student__gender="M").count()
        female = enrollments.filter(student__gender="F").count()
        rows.append(
            {
                "class_room": class_room,
                "level": class_room.level,
                "male": male,
                "female": female,
                "total": male + female,
            }
        )
    total_male = sum(r["male"] for r in rows)
    total_female = sum(r["female"] for r in rows)
    totals = {"male": total_male, "female": total_female, "total": total_male + total_female}

    if request.GET.get("export") == "csv":
        return export_csv_response(
            f"enrollment-{year}.csv",
            ["Level", "Class", "Male", "Female", "Total"],
            [[r["level"], r["class_room"], r["male"], r["female"], r["total"]] for r in rows],
        )
    page_obj = Paginator(rows, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "reports/enrollment_report.html",
        {
            "form": form,
            "year": year,
            "rows": page_obj.object_list,
            "page_obj": page_obj,
            "totals": totals,
            "page_title": "Enrollment Report",
            "page_breadcrumbs": [("Home", "dashboard:index"), ("Reports", "reports:index"), ("Enrollment Report", None)],
        },
    )


def attendance_report(request):
    """Per-student attendance summary for a class and optional term."""
    form = ClassTermReportForm(request.GET or None)
    class_room = None
    term = None
    if form.is_valid():
        class_room = form.cleaned_data["class_room"]
        term = form.cleaned_data["term"]
    if class_room is None:
        return render(
            request,
            "reports/attendance_report.html",
            {
                "form": form,
                "class_room": None,
                "rows": [],
                "page_title": "Attendance Report",
                "page_breadcrumbs": [("Home", "dashboard:index"), ("Reports", "reports:index"), ("Attendance Report", None)],
            },
        )
    enrollments = (
        StudentEnrollment.objects.filter(class_room=class_room, academic_year__is_current=True, is_active=True)
        .select_related("student")
        .order_by("student__last_name", "student__first_name")
    )
    rows = []
    for enrollment in enrollments:
        student = enrollment.student
        summary = attendance_summary(student, term=term, class_room=class_room)
        rows.append({"student": student, **summary})

    if request.GET.get("export") == "csv":
        return export_csv_response(
            f"attendance-{class_room}.csv",
            ["Admission No", "Student", "Present", "Absent", "Late", "Excused", "Total", "Rate (%)"],
            [
                [r["student"].admission_number, r["student"].get_full_name, r["present"], r["absent"], r["late"], r["excused"], r["total"], r["attendance_rate"]]
                for r in rows
            ],
        )
    page_obj = Paginator(rows, 25).get_page(request.GET.get("page"))
    return render(
        request,
        "reports/attendance_report.html",
        {
            "form": form,
            "class_room": class_room,
            "term": term,
            "rows": page_obj.object_list,
            "page_obj": page_obj,
            "page_title": f"Attendance Report - {class_room}",
            "page_breadcrumbs": [("Home", "dashboard:index"), ("Reports", "reports:index"), ("Attendance Report", None)],
        },
    )


def directory_report(request):
    """Printable directory of all students."""
    students = Student.objects.select_related().filter(is_active=True).order_by("last_name", "first_name")
    entries = []
    for student in students:
        entries.append(
            {
                "student": student,
                "class_room": student.current_class(),
                "guardians": [link.guardian for link in student.guardians_links.select_related("guardian").filter(is_active=True)],
            }
        )
    if request.GET.get("export") == "csv":
        return export_csv_response(
            "student-directory.csv",
            ["Admission No", "Student", "Gender", "Class", "Phone", "Email", "Guardian"],
            [
                [
                    entry["student"].admission_number,
                    entry["student"].get_full_name,
                    entry["student"].get_gender_display(),
                    entry["class_room"] or "",
                    entry["student"].phone_number,
                    entry["student"].email,
                    "; ".join(str(g) for g in entry["guardians"]),
                ]
                for entry in entries
            ],
        )
    page_obj = Paginator(entries, 50).get_page(request.GET.get("page"))
    return render(
        request,
        "reports/directory_report.html",
        {
            "entries": page_obj.object_list,
            "page_obj": page_obj,
            "page_title": "Student Directory",
            "page_breadcrumbs": [("Home", "dashboard:index"), ("Reports", "reports:index"), ("Student Directory", None)],
        },
    )


def term_wise_results(request):
    """Show student reports for a selected class, year, and report type.

    A report type of first/second/third term renders only that term's report,
    while cumulative renders all available terms of the academic year combined.
    """
    form = TermResultReportForm(request.GET or None)
    class_room = None
    academic_year = None
    report_type = None
    selected_term = None
    rows = []
    terms = []
    subjects = []

    if form.is_valid():
        class_room = form.cleaned_data.get("class_room")
        academic_year = form.cleaned_data.get("academic_year")
        report_type = form.cleaned_data.get("report_type")
        selected_term = form.cleaned_data.get("term")
    else:
        academic_year = AcademicYear.objects.filter(is_current=True).first()

    if class_room and academic_year:
        year_terms = list(Term.objects.filter(academic_year=academic_year).order_by("start_date"))
        term_names = [t.name for t in year_terms]

        if report_type == TermResultReportForm.ReportType.CUMULATIVE:
            terms = term_names
            enrollments = (
                StudentEnrollment.objects.filter(class_room=class_room, academic_year=academic_year, is_active=True)
                .select_related("student")
                .order_by("student__last_name", "student__first_name")
            )
            for enrollment in enrollments:
                student = enrollment.student
                term_scores = {name: None for name in term_names}
                term_counts = {name: 0 for name in term_names}
                for result in StudentResult.objects.filter(student=student, class_room=class_room).select_related("examination__term"):
                    term_name = result.examination.term.name
                    if term_name in term_scores:
                        if term_scores[term_name] is None:
                            term_scores[term_name] = 0
                        term_scores[term_name] += result.total_score
                        term_counts[term_name] += 1
                for term_name in term_names:
                    if term_scores[term_name] is not None and term_counts[term_name] > 0:
                        term_scores[term_name] = round(term_scores[term_name] / term_counts[term_name], 2)
                rows.append({"student": student, "term_scores": term_scores})
        else:
            term_index = {"first": 0, "second": 1, "third": 2}.get(report_type, 0)
            term = None
            if selected_term and selected_term.academic_year_id == academic_year.pk:
                term = selected_term
            elif term_index < len(year_terms):
                term = year_terms[term_index]
            if term:
                selected_term = term
                rows, subjects = term_report_rows(class_room, academic_year, term)
                data = form.data.copy()
                data["term"] = selected_term.pk
                form.data = data

    page_obj = Paginator(rows, 25).get_page(request.GET.get("page")) if rows else None

    context = {
        "form": form,
        "class_room": class_room,
        "academic_year": academic_year,
        "report_type": report_type,
        "report_type_display": (
            TermResultReportForm.ReportType(report_type).label if report_type else ""
        ),
        "selected_term": selected_term,
        "rows": page_obj.object_list if page_obj else rows,
        "page_obj": page_obj,
        "terms": terms,
        "subjects": subjects,
        "page_title": "Terminal Reports",
        "page_breadcrumbs": [("Home", "dashboard:index"), ("Reports", "reports:index"), ("Terminal Reports", None)],
    }
    return render(request, "reports/term_wise_results.html", context)


def term_report_rows(class_room, academic_year, term):
    """Build per-student subject scores and averages for a single term report."""
    subjects = list(class_room.subjects.all().order_by("name"))
    enrollments = (
        StudentEnrollment.objects.filter(class_room=class_room, academic_year=academic_year, is_active=True)
        .select_related("student")
        .order_by("student__last_name", "student__first_name")
    )
    rows = []
    for enrollment in enrollments:
        student = enrollment.student
        scores = {
            result.subject_id: result.total_score
            for result in StudentResult.objects.filter(
                student=student,
                class_room=class_room,
                examination__term=term,
                examination__academic_year=academic_year,
            ).select_related("subject")
        }
        present = [scores[subject.pk] for subject in subjects if subject.pk in scores]
        average = round(sum(present) / len(present), 2) if present else 0
        rows.append({"student": student, "scores": scores, "average": average})
    rows.sort(key=lambda r: r["average"], reverse=True)
    for index, row in enumerate(rows, start=1):
        row["position"] = index
    return rows, subjects


def cumulative_report(request, student_pk, class_pk, year_pk):
    """Cumulative report card for a student across all terms."""
    from promotions.models import PromotionRecord
    from promotions.services import next_class_room, promotion_threshold

    student = get_object_or_404(Student, pk=student_pk)
    class_room = get_object_or_404(ClassRoom, pk=class_pk)
    academic_year = get_object_or_404(AcademicYear, pk=year_pk)
    profile = SchoolProfile.get()

    terms = list(
        Term.objects.filter(academic_year=academic_year)
        .order_by("start_date")
        .values_list("name", flat=True)
    )
    subjects = list(class_room.subjects.all().order_by("name"))

    rows = []
    for subject in subjects:
        row = {"subject": subject, "scores": {}, "average": 0}
        total = 0
        count = 0
        for term_name in terms:
            result = (
                StudentResult.objects.filter(
                    student=student,
                    subject=subject,
                    class_room=class_room,
                    examination__term__name=term_name,
                    examination__academic_year=academic_year,
                )
                .select_related("examination__term")
                .first()
            )
            score = result.total_score if result else None
            row["scores"][term_name] = score
            if score is not None:
                total += score
                count += 1
        row["average"] = round(total / count, 2) if count else 0
        row["grade"], row["remark"] = compute_grade(Decimal(str(row["average"])))
        rows.append(row)

    overall_average = round(sum(r["average"] for r in rows) / len(rows), 2) if rows else 0
    final_grade, _ = compute_grade(overall_average)

    remarks = {}
    for row in rows:
        result = (
            StudentResult.objects.filter(
                student=student,
                subject=row["subject"],
                class_room=class_room,
                examination__academic_year=academic_year,
            )
            .exclude(remark="")
            .first()
        )
        remarks[row["subject"]] = result.remark if result else ""

    promotion_record = PromotionRecord.objects.filter(student=student, from_class=class_room).first()

    promotion_threshold_value = promotion_threshold()
    if overall_average is not None and overall_average < promotion_threshold_value:
        promotion_outcome = "DEMOTED"
        promoted_to = None
    else:
        promoted_to = next_class_room(class_room)
        promotion_outcome = "GRADUATED" if promoted_to is None else "PROMOTED"

    report_remark = StudentReportRemark.objects.filter(student=student, class_room=class_room, academic_year=academic_year).first()
    teacher_remark = report_remark.teacher_remark if report_remark else ""
    headmaster_remark = report_remark.headmaster_remark if report_remark else ""

    remarks_text = " ".join([r for r in remarks.values() if r])

    context = {
        "profile": profile,
        "student": student,
        "class_room": class_room,
        "academic_year": academic_year,
        "terms": terms,
        "rows": rows,
        "overall_average": overall_average,
        "final_grade": final_grade,
        "remarks": remarks,
        "remarks_text": remarks_text,
        "teacher_remark": teacher_remark,
        "headmaster_remark": headmaster_remark,
        "promotion_record": promotion_record,
        "promoted_to": promoted_to,
        "promotion_outcome": promotion_outcome,
        "promotion_threshold": promotion_threshold_value,
        "page_title": f"Cumulative Report - {student.get_full_name}",
        "page_breadcrumbs": [
            ("Home", "dashboard:index"),
            ("Reports", "reports:index"),
            ("Terminal Reports", "reports:term_wise_results"),
            ("Cumulative Report", None),
        ],
    }
    return render(request, "reports/cumulative_report.html", context)


def save_report_remarks(request):
    """Save remarks via AJAX."""
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid method"}, status=405)

    student_pk = request.POST.get("student_pk")
    class_pk = request.POST.get("class_pk")
    year_pk = request.POST.get("year_pk")
    remark_type = request.POST.get("type")
    value = request.POST.get("value", "").strip()
    subject_pk = request.POST.get("subject_pk")

    try:
        student = Student.objects.get(pk=student_pk)
        class_room = ClassRoom.objects.get(pk=class_pk)
        academic_year = AcademicYear.objects.get(pk=year_pk)
    except (Student.DoesNotExist, ClassRoom.DoesNotExist, AcademicYear.DoesNotExist):
        return JsonResponse({"success": False, "error": "Invalid reference"}, status=404)

    if remark_type == "subject" and subject_pk:
        try:
            subject = Subject.objects.get(pk=subject_pk)
            result = StudentResult.objects.filter(
                student=student, subject=subject, class_room=class_room,
                examination__academic_year=academic_year
            ).order_by("-examination__term__start_date").first()
            if result:
                result.remark = value
                result.save(update_fields=["remark"])
            return JsonResponse({"success": True})
        except Subject.DoesNotExist:
            return JsonResponse({"success": False, "error": "Invalid subject"}, status=404)
    elif remark_type in ("teacher", "headmaster"):
        report_remark, _ = StudentReportRemark.objects.get_or_create(
            student=student, class_room=class_room, academic_year=academic_year
        )
        if remark_type == "teacher":
            report_remark.teacher_remark = value
        else:
            report_remark.headmaster_remark = value
        report_remark.save()
        return JsonResponse({"success": True})

    return JsonResponse({"success": False, "error": "Invalid remark type"}, status=400)
