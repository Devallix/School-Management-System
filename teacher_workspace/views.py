"""Views for the teacher workspace application."""

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.views.generic import ListView, TemplateView

from academics.models import ClassRoom
from academics.services import get_current_academic_year, get_current_term
from students.models import StudentEnrollment
from teachers.models import Teacher


WORKSPACE_VIEW_PERMISSION = "teacher_workspace.view_teacher_workspace"


def _teacher_or_admin(user) -> bool:
    """Allow superusers, granted roles, and teachers with a linked profile."""
    if user.is_superuser:
        return True
    if user.has_perm(WORKSPACE_VIEW_PERMISSION):
        return True
    if getattr(user, "role", None) and user.role.name == "Teacher":
        return True
    return hasattr(user, "teacher_profile")


class TeacherWorkspaceMixin(UserPassesTestMixin):
    def test_func(self):
        return _teacher_or_admin(self.request.user)


class SuperuserOnlyMixin(UserPassesTestMixin):
    """Restrict a page to superusers only."""

    def test_func(self):
        return self.request.user.is_superuser


def _teacher_dashboard_context(teacher, year, term):
    """Context for a single teacher's personal workspace."""
    queryset = teacher.class_assignments.select_related("class_room", "class_room__level", "academic_year")
    if year:
        queryset = queryset.filter(academic_year=year)
    assignments = list(
        queryset.annotate(
            students_count=Count(
                "class_room__enrollments",
                filter=Q(class_room__enrollments__is_current=True, class_room__enrollments__is_active=True),
            )
        )
    )
    classes = [a.class_room for a in assignments]
    students_total = 0
    students = []
    if classes:
        student_qs = StudentEnrollment.objects.filter(
            class_room__in=classes, is_current=True, is_active=True
        ).select_related("student", "class_room")
        if year:
            student_qs = student_qs.filter(academic_year=year)
        students_total = student_qs.count()
        students = list(student_qs[:12])
    subjects = list(
        teacher.subject_assignments.select_related("subject", "academic_year").all()
    )
    form_teacher_class_ids = list(
        teacher.class_assignments.filter(is_form_teacher=True).values_list("class_room_id", flat=True)
    )
    return {
        "teacher": teacher,
        "is_overview": False,
        "academic_year": year,
        "current_term": term,
        "class_assignments": assignments,
        "subjects": subjects,
        "students_total": students_total,
        "students": students,
        "form_teacher_class_ids": form_teacher_class_ids,
        "teachers_total": 0,
        "classes_total": 0,
    }


def _workspace_overview_context(year):
    """Context for the school-wide overview shown to workspace permission holders."""
    from teachers.models import TeacherClassAssignment, TeacherSubjectAssignment

    queryset = TeacherClassAssignment.objects.select_related("teacher", "class_room", "class_room__level", "academic_year")
    if year:
        queryset = queryset.filter(academic_year=year)
    assignments = list(
        queryset.annotate(
            students_count=Count(
                "class_room__enrollments",
                filter=Q(class_room__enrollments__is_current=True, class_room__enrollments__is_active=True),
            )
        ).order_by("class_room__name")
    )
    classes_total = len({a.class_room_id for a in assignments})
    teachers_total = Teacher.objects.filter(is_active=True).count()
    subjects = list(
        TeacherSubjectAssignment.objects.select_related("subject", "teacher").all()[:60]
    )
    student_qs = StudentEnrollment.objects.filter(is_current=True, is_active=True).select_related("student", "class_room")
    if year:
        student_qs = student_qs.filter(academic_year=year)
    students_total = student_qs.count()
    students = list(student_qs[:12])
    return {
        "is_overview": True,
        "academic_year": year,
        "class_assignments": assignments,
        "subjects": subjects,
        "students_total": students_total,
        "students": students,
        "form_teacher_class_ids": [],
        "teachers_total": teachers_total,
        "classes_total": classes_total,
    }


def _superuser_teacher_list(year):
    """Teachers list shown to superusers so they can open any teacher's workspace."""
    from teachers.models import TeacherClassAssignment

    queryset = TeacherClassAssignment.objects.select_related("teacher", "class_room", "academic_year")
    if year:
        queryset = queryset.filter(academic_year=year)
    assignments = list(
        queryset.annotate(
            students_count=Count(
                "class_room__enrollments",
                filter=Q(class_room__enrollments__is_current=True, class_room__enrollments__is_active=True),
            )
        )
    )
    counts = {}
    for assignment in assignments:
        entry = counts.setdefault(assignment.teacher_id, {"classes": 0, "students": 0})
        entry["classes"] += 1
        entry["students"] += assignment.students_count
    teachers = Teacher.objects.filter(is_active=True).select_related("user").order_by("last_name", "first_name")
    return {
        "teachers": teachers,
        "class_counts": counts,
        "academic_year": year,
    }


class TeacherDashboardView(LoginRequiredMixin, TeacherWorkspaceMixin, TemplateView):
    template_name = "teacher_workspace/dashboard.html"

    def get_template_names(self):
        if self.request.user.is_superuser:
            return ["teacher_workspace/teacher_list.html"]
        return ["teacher_workspace/dashboard.html"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = get_current_academic_year()
        term = get_current_term()
        context["teacher"] = None
        context["is_overview"] = False
        if self.request.user.is_superuser:
            data = _superuser_teacher_list(year)
            teachers = list(data["teachers"])
            page_obj = Paginator(teachers, 20).get_page(self.request.GET.get("page"))
            data["teachers"] = page_obj.object_list
            data["page_obj"] = page_obj
            context.update(data)
        else:
            teacher = getattr(self.request.user, "teacher_profile", None)
            if teacher:
                context.update(_teacher_dashboard_context(teacher, year, term))
            elif self.request.user.has_perm(WORKSPACE_VIEW_PERMISSION):
                context.update(_workspace_overview_context(year))
            else:
                context["current_term"] = term
        context["page_title"] = "Teacher Workspace"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Teacher Workspace", None)]
        return context


class TeacherWorkspaceDetailView(LoginRequiredMixin, SuperuserOnlyMixin, TemplateView):
    """Superuser-only view of a specific teacher's personal workspace."""

    template_name = "teacher_workspace/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        teacher = get_object_or_404(Teacher, pk=self.kwargs["pk"])
        year = get_current_academic_year()
        term = get_current_term()
        context.update(_teacher_dashboard_context(teacher, year, term))
        context["page_title"] = f"{teacher.get_full_name} - Teacher Workspace"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Teacher Workspace", "teacher_workspace:index"),
            (teacher.get_full_name, None),
        ]
        return context


class ClassRosterView(LoginRequiredMixin, TeacherWorkspaceMixin, ListView):
    template_name = "teacher_workspace/class_roster.html"
    paginate_by = 25
    context_object_name = "students"

    def get_queryset(self):
        class_room = self.get_class()
        return StudentEnrollment.objects.filter(
            class_room=class_room, is_current=True, is_active=True
        ).select_related("student")

    def get_class(self):
        return get_object_or_404(ClassRoom, pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        class_room = self.get_class()
        context["class_room"] = class_room
        context["page_title"] = f"Class Roster - {class_room}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Teacher Workspace", "teacher_workspace:index"),
            (str(class_room), None),
        ]
        return context
