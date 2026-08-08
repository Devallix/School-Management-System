"""Views for the analytics application."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, TemplateView

from academics.models import AcademicYear, Term
from core.mixins import EBSPermissionMixin, EBSMSCreateView, EBSMSListView
from core.services import export_csv_response
from students.models import Student

from .forms import RiskAssessmentForm
from .models import StudentRiskFlag
from .services import (
    AnalyticsService,
    RecommendationEngine,
    StudentRiskPrediction,
    generate_risk_flags,
)


def _resolve_year(request, key: str = "year") -> AcademicYear | None:
    year_id = request.GET.get(key, "")
    if year_id:
        return AcademicYear.objects.filter(pk=year_id).first()
    return AcademicYear.objects.filter(is_current=True).first()


def _resolve_term(request, year=None, key: str = "term") -> Term | None:
    term_id = request.GET.get(key, "")
    if term_id:
        return Term.objects.filter(pk=term_id).first()
    if year:
        return (
            Term.objects.filter(academic_year=year, is_current=True).first()
            or Term.objects.filter(academic_year=year).order_by("-start_date").first()
        )
    return Term.objects.filter(is_current=True).first()


class AnalyticsIndexView(LoginRequiredMixin, EBSPermissionMixin, TemplateView):
    template_name = "analytics/index.html"
    permission_required = "analytics.view_studentriskflag"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = _resolve_year(self.request)
        term = _resolve_term(self.request, year=year)
        context["selected_year"] = year
        context["years"] = AcademicYear.objects.all()
        context["overview"] = AnalyticsService.school_overview()
        context["enrollment_chart"] = AnalyticsService.enrollment_by_year()
        context["gender_chart"] = AnalyticsService.students_by_gender()
        context["class_chart"] = AnalyticsService.class_population(year)
        context["attendance_chart"] = AnalyticsService.attendance_trend()
        context["attendance_overview"] = AnalyticsService.attendance_overview()
        context["subject_chart"] = AnalyticsService.subject_averages(term)
        context["class_perf_chart"] = AnalyticsService.class_performance(year)
        context["top_students"] = AnalyticsService.top_students(term)
        context["collections_chart"] = AnalyticsService.collections_by_month()
        context["expense_chart"] = AnalyticsService.expense_breakdown()
        context["outstanding"] = AnalyticsService.outstanding_balances()
        context["risk_counts"] = self._risk_counts(year)
        context["page_title"] = "Analytics"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Analytics", None)]
        return context

    @staticmethod
    def _risk_counts(year):
        qs = StudentRiskFlag.objects.filter(is_active=True)
        if year:
            qs = qs.filter(academic_year=year)
        return {
            "high": qs.filter(level=StudentRiskFlag.Level.HIGH).count(),
            "medium": qs.filter(level=StudentRiskFlag.Level.MEDIUM).count(),
            "low": qs.filter(level=StudentRiskFlag.Level.LOW).count(),
        }


class AcademicAnalyticsView(LoginRequiredMixin, TemplateView):
    template_name = "analytics/academic.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = _resolve_year(self.request)
        term = _resolve_term(self.request)
        context["selected_year"] = year
        context["selected_term"] = term
        context["years"] = AcademicYear.objects.all()
        context["terms"] = Term.objects.all()
        context["class_perf_chart"] = AnalyticsService.class_performance(year)
        context["subject_chart"] = AnalyticsService.subject_averages(term)
        context["top_students"] = AnalyticsService.top_students(term)
        context["page_title"] = "Academic Analytics"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Analytics", "analytics:index"), ("Academic", None)]
        return context


class AttendanceAnalyticsView(LoginRequiredMixin, TemplateView):
    template_name = "analytics/attendance.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = _resolve_year(self.request)
        context["selected_year"] = year
        context["years"] = AcademicYear.objects.all()
        context["attendance_chart"] = AnalyticsService.attendance_trend()
        context["by_class_chart"] = AnalyticsService.attendance_by_class(year)
        context["overview"] = AnalyticsService.attendance_overview()
        context["page_title"] = "Attendance Analytics"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Analytics", "analytics:index"), ("Attendance", None)]
        return context


class FinanceAnalyticsView(LoginRequiredMixin, TemplateView):
    template_name = "analytics/finance.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["collections_chart"] = AnalyticsService.collections_by_month()
        context["expense_chart"] = AnalyticsService.expense_breakdown()
        context["outstanding"] = AnalyticsService.outstanding_balances()
        context["page_title"] = "Finance Analytics"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Analytics", "analytics:index"), ("Finance", None)]
        return context


class RiskListView(LoginRequiredMixin, ListView):
    model = StudentRiskFlag
    template_name = "analytics/risk_list.html"
    context_object_name = "flags"
    paginate_by = 20

    def get_queryset(self):
        qs = StudentRiskFlag.objects.select_related("student", "academic_year").filter(is_active=True)
        level = self.request.GET.get("level", "").upper()
        if level:
            qs = qs.filter(level=level)
        year = _resolve_year(self.request)
        if year:
            qs = qs.filter(academic_year=year)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(student__first_name__icontains=q)
                | Q(student__last_name__icontains=q)
                | Q(student__admission_number__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["selected_year"] = _resolve_year(self.request)
        context["years"] = AcademicYear.objects.all()
        context["level_filter"] = self.request.GET.get("level", "").upper()
        context["page_title"] = "Risk Assessment"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Analytics", "analytics:index"), ("Risk Assessment", None)]
        return context


class RiskDetailView(LoginRequiredMixin, TemplateView):
    template_name = "analytics/risk_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        flag = get_object_or_404(StudentRiskFlag, pk=kwargs["pk"])
        context["flag"] = flag
        context["student"] = flag.student
        context["recommendations"] = RecommendationEngine.recommend_for(flag.student, flag.academic_year)
        context["history"] = flag.student.risk_flags.filter(is_active=True).exclude(pk=flag.pk).order_by("-assessed_on")[:10]
        context["page_title"] = f"Risk Profile - {flag.student}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Analytics", "analytics:index"),
            ("Risk Assessment", "analytics:risk_list"),
            ("Profile", None),
        ]
        return context


class RiskAssessmentView(EBSMSListView):
    """Assess a student against the current (or chosen) academic year."""

    model = Student
    template_name = "analytics/risk_assess.html"
    context_object_name = "students"
    paginate_by = 15
    module_name = "Risk Assessment"

    def get_queryset(self):
        qs = Student.objects.filter(is_active=True)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(admission_number__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = _resolve_year(self.request)
        context["selected_year"] = year
        context["years"] = AcademicYear.objects.all()
        context["form"] = RiskAssessmentForm(initial={"academic_year": year})
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Analytics", "analytics:index"), ("Assess Risk", None)]
        return context

    def post(self, request, *args, **kwargs):
        form = RiskAssessmentForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please select a valid academic year.")
            return redirect("analytics:risk_assess")
        year = form.cleaned_data["academic_year"]
        if request.POST.get("action") == "assess_all":
            count = generate_risk_flags(academic_year=year, user=request.user)
            messages.success(request, f"Risk assessment generated for {count} student(s) in {year}.")
        else:
            student = get_object_or_404(Student, pk=request.POST.get("student_id"))
            assessment = StudentRiskPrediction.assess(student, year)
            StudentRiskFlag.objects.update_or_create(
                student=student,
                academic_year=year,
                defaults={
                    "level": assessment["level"],
                    "attendance_rate": assessment["attendance_rate"],
                    "average_score": assessment["average_score"],
                    "flags": ", ".join(assessment["flags"]) if assessment["flags"] else "None",
                    "recommendations": "\n".join(assessment["recommendations"]),
                },
            )
            messages.success(request, f"Risk assessment completed for {student}.")
        return redirect("analytics:risk_list")


def risk_export(request):
    """CSV export of persisted risk flags."""
    qs = StudentRiskFlag.objects.select_related("student", "academic_year").filter(is_active=True)
    year = _resolve_year(request)
    if year:
        qs = qs.filter(academic_year=year)
    headers = [
        "Student",
        "Admission Number",
        "Academic Year",
        "Risk Level",
        "Attendance Rate (%)",
        "Average Score",
        "Flags",
        "Assessed On",
    ]
    rows = []
    for flag in qs:
        rows.append(
            [
                str(flag.student),
                flag.student.admission_number,
                str(flag.academic_year),
                flag.get_level_display(),
                flag.attendance_rate,
                flag.average_score,
                flag.flags,
                flag.assessed_on,
            ]
        )
    return export_csv_response("risk_assessment.csv", headers, rows)
