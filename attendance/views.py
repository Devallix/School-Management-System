"""Views for the attendance application."""

from datetime import date

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.generic import DetailView, ListView, TemplateView

from academics.models import AcademicYear, ClassRoom, Term
from core.mixins import EBSPermissionMixin
from core.services import export_csv_response
from students.models import Student, StudentEnrollment

from .forms import AttendanceEntryFormSet, AttendanceFilterForm, AttendanceSessionForm, teacher_class_queryset
from .models import AttendanceRecord
from .services import attendance_summary, class_attendance_on, mark_attendance


class AttendanceListView(LoginRequiredMixin, EBSPermissionMixin, ListView):
    """Recent attendance records with filters."""

    model = AttendanceRecord
    template_name = "attendance/attendance_list.html"
    permission_required = "attendance.view_attendancerecord"
    context_object_name = "records"
    paginate_by = 25

    def get_queryset(self):
        form = AttendanceFilterForm(self.request.GET or None)
        qs = AttendanceRecord.objects.select_related("student", "class_room", "academic_year", "term").all()
        if form.is_valid():
            filters = Q()
            if form.cleaned_data["class_room"]:
                filters &= Q(class_room=form.cleaned_data["class_room"])
            if form.cleaned_data["term"]:
                filters &= Q(term=form.cleaned_data["term"])
            if form.cleaned_data["status"]:
                filters &= Q(status=form.cleaned_data["status"])
            if form.cleaned_data["date"]:
                filters &= Q(date=form.cleaned_data["date"])
            qs = qs.filter(filters)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = AttendanceFilterForm(self.request.GET or None)
        context["summary"] = self._summary(context["object_list"])
        context["page_title"] = "Attendance"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Attendance", None)]
        return context

    @staticmethod
    def _summary(records):
        total = records.count()
        present = sum(1 for r in records if r.status == AttendanceRecord.Status.PRESENT)
        absent = sum(1 for r in records if r.status == AttendanceRecord.Status.ABSENT)
        late = sum(1 for r in records if r.status == AttendanceRecord.Status.LATE)
        excused = sum(1 for r in records if r.status == AttendanceRecord.Status.EXCUSED)
        return {"total": total, "present": present, "absent": absent, "late": late, "excused": excused}


def take_attendance(request, class_pk=None, year=None, month=None, day=None):
    """Take or update attendance for a class on a selected date."""
    selected_date = date(year, month, day) if year and month and day else date.today()
    selected_class = get_object_or_404(ClassRoom, pk=class_pk) if class_pk else None

    session_form = AttendanceSessionForm(request.GET or None, user=request.user)
    if session_form.is_valid():
        selected_class = session_form.cleaned_data["class_room"] or selected_class
        selected_date = session_form.cleaned_data["date"] or selected_date

    if selected_class is not None and not teacher_class_queryset(request.user).filter(pk=selected_class.pk).exists():
        messages.error(request, "You can only take attendance for classes assigned to you.")
        return redirect("attendance:take")

    if selected_class is None:
        return render(
            request,
            "attendance/attendance_take.html",
            {
                "session_form": session_form,
                "selected_class": None,
                "selected_date": selected_date,
                "page_title": "Take Attendance",
                "page_breadcrumbs": [("Home", "dashboard:index"), ("Attendance", "attendance:list"), ("Take Attendance", None)],
            },
        )

    enrollments = list(
        StudentEnrollment.objects.filter(class_room=selected_class, is_current=True, is_active=True)
        .select_related("student")
        .order_by("student__last_name", "student__first_name")
    )
    students = [enrollment.student for enrollment in enrollments]

    existing = {r.student_id: r for r in AttendanceRecord.objects.filter(class_room=selected_class, date=selected_date)}

    if request.method == "POST":
        formset = AttendanceEntryFormSet(request.POST, prefix="attendance")
        if formset.is_valid():
            saved = 0
            for student, form in zip(students, formset.forms):
                mark_attendance(
                    student=student,
                    class_room=selected_class,
                    status=form.cleaned_data["status"],
                    date=selected_date,
                    check_in_time=form.cleaned_data["check_in_time"],
                    remarks=form.cleaned_data["remarks"],
                    user=request.user,
                )
                saved += 1
            messages.success(request, f"Attendance saved for {saved} student(s) on {selected_date:%d %b %Y}.")
            return redirect("attendance:take_class", class_pk=selected_class.pk)
    else:
        initial = []
        for student in students:
            record = existing.get(student.pk)
            initial.append(
                {
                    "status": record.status if record else AttendanceRecord.Status.PRESENT,
                    "check_in_time": record.check_in_time if record else "",
                    "remarks": record.remarks if record else "",
                }
            )
        formset = AttendanceEntryFormSet(initial=initial, prefix="attendance")

    existing_ids = set(existing)
    already = [s for s in students if s.pk in existing_ids]
    return render(
        request,
        "attendance/attendance_take.html",
        {
            "formset": formset,
            "formset_zip": zip(formset.forms, students),
            "students": students,
            "already_recorded": len(already),
            "session_form": session_form,
            "selected_class": selected_class,
            "selected_date": selected_date,
            "class_summary": class_attendance_on(selected_class, selected_date),
            "page_title": f"Take Attendance - {selected_class}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Attendance", "attendance:list"),
                (str(selected_class), None),
            ],
        },
    )


class StudentAttendanceReportView(LoginRequiredMixin, DetailView):
    """Attendance summary for a single student."""

    model = Student
    template_name = "attendance/student_report.html"
    context_object_name = "student"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        term = Term.objects.filter(is_current=True).first()
        context["summary"] = attendance_summary(self.object, term=term)
        context["term"] = term
        context["records"] = AttendanceRecord.objects.filter(student=self.object).select_related("class_room", "term")[:30]
        context["page_title"] = f"Attendance - {self.object.get_full_name}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Attendance", "attendance:list"),
            (self.object.get_full_name, None),
        ]
        return context


def attendance_export(request):
    """Export attendance records as CSV."""
    qs = AttendanceRecord.objects.select_related("student", "class_room", "term")
    rows = [
        [
            r.date,
            r.student.admission_number,
            r.student.get_full_name,
            r.class_room,
            r.term or "",
            r.get_status_display(),
            r.check_in_time.strftime("%H:%M") if r.check_in_time else "",
            r.remarks,
        ]
        for r in qs
    ]
    return export_csv_response(
        "attendance.csv",
        ["Date", "Admission No", "Student", "Class", "Term", "Status", "Check-In", "Remarks"],
        rows,
    )
