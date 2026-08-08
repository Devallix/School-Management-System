"""Views for the students application."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, UpdateView

from urllib.parse import urlencode

from core.mixins import (
    EBSMSCreateView,
    EBSMSDeleteView,
    EBSMSListView,
    EBSMSUpdateView,
    ToggleActiveView,
)
from core.models import AuditLog
from core.services import export_csv_response

from academics.models import AcademicYear, ClassRoom, Subject, Term

from .forms import (
    AdmissionApplicationForm,
    AdmissionStatusForm,
    GuardianCreateForm,
    GuardianForm,
    StudentDocumentForm,
    StudentEnrollmentForm,
    StudentEnrollmentImportForm,
    StudentForm,
    StudentGuardianQuickForm,
    StudentImportForm,
    StudentSubjectForm,
)
from .models import (
    AdmissionApplication,
    Guardian,
    Student,
    StudentDocument,
    StudentEnrollment,
    StudentGuardian,
    StudentSubject,
)
from .services import (
    create_or_link_guardian,
    enroll_student,
    import_students_from_excel,
    link_guardian,
    register_student_from_application,
)

CSV_HEADERS = ["Admission No", "First Name", "Last Name", "Gender", "Date of Birth", "Phone", "Email"]


class StudentListView(EBSMSListView):
    model = Student
    template_name = "students/student_list.html"
    permission_required = "students.view_student"
    search_fields = ("first_name", "last_name", "admission_number", "email")
    filter_choices = {"gender": Student.Gender.choices}
    module_name = "Students"
    add_url_name = "students:add"
    delete_all_url_name = "students:student_delete_all"
    extra_breadcrumbs = (("Students", None),)
    paginate_by = 15

    def _is_ajax(self):
        return self.request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def _pagination_query(self):
        params = {}
        q = self.request.GET.get("q", "").strip()
        if q:
            params["q"] = q
        gender = self.request.GET.get("gender", "").strip()
        if gender:
            params["gender"] = gender
        return urlencode(params)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["pagination_query"] = self._pagination_query()
        return context

    def get_template_names(self):
        if self._is_ajax():
            return ["students/_student_table.html"]
        return super().get_template_names()

    def render_to_response(self, context, **response_kwargs):
        if not self._is_ajax():
            return super().render_to_response(context, **response_kwargs)
        tbody = render_to_string("students/_student_table.html", context, request=self.request)
        pagination = ""
        if context.get("is_paginated") and context.get("page_obj"):
            pagination = render_to_string(
                "students/_student_pagination.html",
                {"page_obj": context["page_obj"], "query": context["pagination_query"]},
                request=self.request,
            )
        return JsonResponse({"tbody": tbody, "pagination": pagination})


class StudentCreateView(EBSMSCreateView):
    model = Student
    form_class = StudentForm
    template_name = "core/form.html"
    success_url = reverse_lazy("students:list")
    module_name = "Student"
    module_url_name = "students:list"
    extra_breadcrumbs = (("Students", None),)


class StudentUpdateView(EBSMSUpdateView):
    model = Student
    form_class = StudentForm
    template_name = "core/form.html"
    module_name = "Student"
    module_url_name = "students:list"
    extra_breadcrumbs = (("Students", None),)

    def get_success_url(self):
        return reverse_lazy("students:detail", kwargs={"pk": self.object.pk})


class StudentDeleteView(EBSMSDeleteView):
    model = Student
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("students:list")
    module_name = "Student"
    module_url_name = "students:list"
    extra_breadcrumbs = (("Students", None),)


@login_required
def student_delete_all(request):
    """Delete every student after confirmation."""
    students = Student.objects.all()
    count = students.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=Student.__name__,
                description=f"Deleted all {count} students.",
            )
            students.delete()
            messages.success(request, f"All {count} students deleted.")
        else:
            messages.info(request, "There are no students to delete.")
        return redirect("students:list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all students",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "students:list",
        },
    )


class StudentDetailView(LoginRequiredMixin, DetailView):
    model = Student
    template_name = "students/student_detail.html"
    context_object_name = "student"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student = self.object
        context["page_title"] = student.get_full_name
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Students", "students:list"),
            (student.get_full_name, None),
        ]
        context["guardians"] = student.guardians_links.select_related("guardian").all()
        context["enrollments"] = student.enrollments.select_related("academic_year", "class_room").all()
        context["documents"] = student.documents.all()
        context["attendance"] = self._attendance(student)
        context["results"] = self._results(student)

        offered = []
        for enrollment in context["enrollments"]:
            for subject in enrollment.class_room.subjects.all():
                offered.append(
                    {
                        "academic_year": enrollment.academic_year,
                        "class_room": enrollment.class_room,
                        "subject": subject,
                    }
                )
        context["offered_subjects"] = offered
        return context

    @staticmethod
    def _attendance(student):
        from django.apps import apps

        try:
            model = apps.get_model("attendance", "StudentAttendance")
        except LookupError:
            return []
        return list(model.objects.filter(student=student).select_related("class_room")[:10])

    @staticmethod
    def _results(student):
        from django.apps import apps

        try:
            model = apps.get_model("results", "StudentResult")
        except LookupError:
            return []
        return list(model.objects.filter(student=student).select_related("subject", "examination")[:10])


@login_required
def student_add_subject(request, pk):
    """Add a subject to a student for a given academic year via AJAX."""
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        form = StudentSubjectForm(request.POST)
        if form.is_valid():
            student_subject, created = StudentSubject.objects.get_or_create(
                student=student,
                subject=form.cleaned_data["subject"],
                academic_year=form.cleaned_data["academic_year"],
            )
            if created:
                AuditLog.record(
                    user=request.user,
                    action=AuditLog.Action.CREATE,
                    model_name="StudentSubject",
                    object_id=student_subject.pk,
                    description=f"Added subject {student_subject.subject} to {student} for {student_subject.academic_year}.",
                )
            return JsonResponse(
                {
                    "success": True,
                    "subject": str(student_subject.subject),
                    "academic_year": str(student_subject.academic_year),
                    "subject_pk": student_subject.subject.pk,
                    "academic_year_pk": student_subject.academic_year.pk,
                }
            )
        return JsonResponse({"success": False, "errors": form.errors}, status=400)
    return JsonResponse({"success": False}, status=405)


class StudentToggleView(ToggleActiveView):
    model = Student
    module_name = "Student"
    list_url_name = "students:list"


def student_export(request):
    """Export the filtered student list as a CSV file."""
    students = Student.objects.all()
    rows = [
        [
            s.admission_number,
            s.first_name,
            s.last_name,
            s.get_gender_display() if s.gender else "",
            s.date_of_birth,
            s.phone_number,
            s.email,
        ]
        for s in students
    ]
    return export_csv_response("students.csv", CSV_HEADERS, rows)


@login_required
def student_import(request):
    """Import students from an uploaded Excel workbook."""
    form = StudentImportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            imported, errors = import_students_from_excel(form.cleaned_data["file"])
        except ValueError as exc:
            messages.error(request, f"Import failed: {exc}")
            return redirect("students:list")
        if imported:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.CREATE,
                model_name="Student",
                description=f"Imported {imported} student(s) from an Excel file.",
            )
            messages.success(request, f"{imported} student(s) imported successfully.")
        else:
            messages.info(request, "No students were imported.")
        for error in errors[:5]:
            messages.warning(request, error)
        if len(errors) > 5:
            messages.warning(request, f"...and {len(errors) - 5} more row error(s).")
        return redirect("students:list")
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Import Students",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                ("Import Students", None),
            ],
            "cancel_url_name": "students:list",
        },
    )


@login_required
def student_enrollment(request):
    """Bulk-import students from Excel and enroll them into a selected class/year.

    GET with ``class_room``/``academic_year`` query params shows the roster of
    enrolled students; POST with an Excel file imports + enrolls new students
    then redirects back to the roster view.
    """
    initial = {
        "class_room": request.GET.get("class_room") or "",
        "academic_year": request.GET.get("academic_year") or "",
        "term": request.GET.get("term") or "",
    }
    form = StudentEnrollmentImportForm(
        request.POST or None,
        request.FILES or None,
        initial=initial,
    )

    if request.method == "POST" and form.is_valid():
        class_room = form.cleaned_data["class_room"]
        academic_year = form.cleaned_data["academic_year"]
        try:
            imported, errors = import_students_from_excel(
                form.cleaned_data["file"],
                class_room,
                academic_year,
                form.cleaned_data.get("term"),
            )
        except ValueError as exc:
            messages.error(request, f"Import failed: {exc}")
            return redirect("students:enrollment")
        if imported:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.CREATE,
                model_name="Student",
                description=f"Imported and enrolled {imported} student(s) into {class_room} ({academic_year}).",
            )
            messages.success(
                request,
                f"{imported} student(s) imported and enrolled into {class_room} ({academic_year}).",
            )
        else:
            messages.info(request, "No new students were imported.")
        for error in errors[:5]:
            messages.warning(request, error)
        if len(errors) > 5:
            messages.warning(request, f"...and {len(errors) - 5} more row error(s).")
        params = {"class_room": class_room.pk, "academic_year": academic_year.pk}
        if form.cleaned_data.get("term"):
            params["term"] = form.cleaned_data["term"].pk
        return redirect(f"{reverse('students:enrollment')}?{urlencode(params)}")

    enrollments = StudentEnrollment.objects.none()
    page_obj = None
    selected_class = selected_year = None
    class_room_id = request.GET.get("class_room")
    academic_year_id = request.GET.get("academic_year")
    if class_room_id and academic_year_id:
        selected_class = ClassRoom.objects.filter(pk=class_room_id).first()
        selected_year = AcademicYear.objects.filter(pk=academic_year_id).first()
        if selected_class and selected_year:
            enrollments = (
                StudentEnrollment.objects.filter(
                    class_room=selected_class,
                    academic_year=selected_year,
                )
                .select_related("student", "class_room", "academic_year")
                .order_by("student__last_name", "student__first_name")
            )
            page_obj = Paginator(enrollments, 25).get_page(request.GET.get("page"))
            enrollments = page_obj.object_list

    return render(
        request,
        "students/student_enrollment.html",
        {
            "form": form,
            "enrollments": enrollments,
            "page_obj": page_obj,
            "selected_class": selected_class,
            "selected_year": selected_year,
            "terms_data": list(Term.objects.values("id", "name", "academic_year_id")),
            "page_title": "Students Enrollment",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                ("Students Enrollment", None),
            ],
        },
    )


def student_attach_guardian(request, pk):
    """Attach a guardian entered inline (name, relationship, phone) to a student."""
    student = get_object_or_404(Student, pk=pk)
    form = StudentGuardianQuickForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        create_or_link_guardian(student, data["name"], data["phone_number"], data["relationship"])
        messages.success(request, "Guardian linked to student.")
        return redirect("students:detail", pk=student.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Attach Guardian",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                (student.get_full_name, "students:detail"),
                ("Attach Guardian", None),
            ],
            "cancel_url_name": "students:list",
        },
    )


def student_document_upload(request, pk):
    """Upload a document for a student."""
    student = get_object_or_404(Student, pk=pk)
    form = StudentDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.instance.student = student
        form.instance.uploaded_by = request.user
        form.save()
        messages.success(request, "Document uploaded.")
        return redirect("students:detail", pk=student.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Upload Document",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                (student.get_full_name, "students:detail"),
                ("Upload Document", None),
            ],
        },
    )


def student_document_download(request, pk, document_pk):
    """Serve a student document for download (secure access check)."""
    document = get_object_or_404(StudentDocument, pk=document_pk, student_id=pk)
    return redirect(document.document.url)


def student_enroll(request, pk):
    """Enroll a student into a class for an academic year."""
    student = get_object_or_404(Student, pk=pk)
    form = StudentEnrollmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            enroll_student(
                student,
                form.cleaned_data["class_room"],
                form.cleaned_data["academic_year"],
                form.cleaned_data.get("term"),
            )
            messages.success(request, "Student enrolled.")
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect("students:detail", pk=student.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": f"Enroll {student.get_full_name}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                (student.get_full_name, "students:detail"),
                ("Enroll", None),
            ],
        },
    )


class GuardianListView(EBSMSListView):
    model = Guardian
    template_name = "core/list.html"
    permission_required = "students.view_guardian"
    search_fields = ("first_name", "last_name", "phone_number", "email")
    module_name = "Guardians"
    add_url_name = "students:guardian_add"
    columns = (
        ("Name", "get_full_name"),
        ("Phone", "phone_number"),
        ("Email", "email"),
        ("Occupation", "occupation"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "students:guardian_edit", "delete": "students:guardian_delete"}
    delete_all_url_name = "students:guardian_delete_all"
    extra_breadcrumbs = (("Students", None), ("Guardians", None),)


class GuardianCreateView(EBSMSCreateView):
    model = Guardian
    form_class = GuardianCreateForm
    template_name = "core/form.html"
    success_url = reverse_lazy("students:guardian_list")
    module_name = "Guardian"
    module_url_name = "students:guardian_list"
    extra_breadcrumbs = (("Students", None), ("Guardians", None),)

    def form_valid(self, form):
        response = super().form_valid(form)
        student = form.cleaned_data.get("student")
        if student:
            link_kwargs = {"student": student, "guardian": self.object}
            if not StudentGuardian.objects.filter(**link_kwargs).exists():
                link_guardian(student, self.object, StudentGuardian.Relationship.GUARDIAN, is_primary=True)
        return response


class GuardianUpdateView(EBSMSUpdateView):
    model = Guardian
    form_class = GuardianForm
    template_name = "core/form.html"
    success_url = reverse_lazy("students:guardian_list")
    module_name = "Guardian"
    module_url_name = "students:guardian_list"
    extra_breadcrumbs = (("Students", None), ("Guardians", None),)


class GuardianToggleView(ToggleActiveView):
    model = Guardian
    module_name = "Guardian"
    list_url_name = "students:guardian_list"


class GuardianDeleteView(EBSMSDeleteView):
    model = Guardian
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("students:guardian_list")
    module_name = "Guardian"
    module_url_name = "students:guardian_list"
    extra_breadcrumbs = (("Students", None), ("Guardians", None),)


@login_required
def guardian_delete_all(request):
    """Delete every guardian after confirmation."""
    guardians = Guardian.objects.all()
    count = guardians.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=Guardian.__name__,
                description=f"Deleted all {count} guardians.",
            )
            guardians.delete()
            messages.success(request, f"All {count} guardians deleted.")
        else:
            messages.info(request, "There are no guardians to delete.")
        return redirect("students:guardian_list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all guardians",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                ("Guardians", "students:guardian_list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "students:guardian_list",
        },
    )


class AdmissionListView(EBSMSListView):
    model = AdmissionApplication
    template_name = "core/list.html"
    permission_required = "students.view_admissionapplication"
    search_fields = ("first_name", "last_name", "applicant_number", "phone_number")
    filter_choices = {"status": AdmissionApplication.Status.choices}
    module_name = "Admissions"
    add_url_name = "students:admission_add"
    columns = (
        ("Applicant", "get_full_name"),
        ("Gender", "get_gender_display"),
        ("Requested Class", "requested_class"),
        ("Applied On", "applied_on"),
        ("Status", "status"),
    )
    row_urls = {"detail": "students:admission_detail", "delete": "students:admission_delete"}
    delete_all_url_name = "students:admission_delete_all"
    extra_breadcrumbs = (("Students", None), ("Admissions", None),)


class AdmissionCreateView(EBSMSCreateView):
    model = AdmissionApplication
    form_class = AdmissionApplicationForm
    template_name = "core/form.html"
    success_url = reverse_lazy("students:admission_list")
    module_name = "Admission Application"
    module_url_name = "students:admission_list"
    extra_breadcrumbs = (("Students", None), ("Admissions", None),)


class AdmissionDeleteView(EBSMSDeleteView):
    model = AdmissionApplication
    template_name = "core/confirm_delete.html"
    success_url = reverse_lazy("students:admission_list")
    module_name = "Admission Application"
    module_url_name = "students:admission_list"
    extra_breadcrumbs = (("Students", None), ("Admissions", None),)


@login_required
def admission_delete_all(request):
    """Delete every admission application after confirmation."""
    applications = AdmissionApplication.objects.all()
    count = applications.count()

    if request.method == "POST":
        if count:
            AuditLog.record(
                user=request.user,
                action=AuditLog.Action.DELETE,
                model_name=AdmissionApplication.__name__,
                description=f"Deleted all {count} admission applications.",
            )
            applications.delete()
            messages.success(request, f"All {count} admission applications deleted.")
        else:
            messages.info(request, "There are no admission applications to delete.")
        return redirect("students:admission_list")

    return render(
        request,
        "core/confirm_delete.html",
        {
            "object": "all admission applications",
            "page_title": "Confirm Deletion",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Students", "students:list"),
                ("Admissions", "students:admission_list"),
                ("Confirm Deletion", None),
            ],
            "cancel_url_name": "students:admission_list",
        },
    )


class AdmissionDetailView(LoginRequiredMixin, DetailView):
    model = AdmissionApplication
    template_name = "students/admission_detail.html"
    context_object_name = "application"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Admission Application"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Students", "students:list"),
            ("Admissions", "students:admission_list"),
            (str(self.object), None),
        ]
        return context


def admission_update_status(request, pk, status):
    """Approve or reject an admission application."""
    application = get_object_or_404(AdmissionApplication, pk=pk)
    if status not in (AdmissionApplication.Status.APPROVED, AdmissionApplication.Status.REJECTED):
        return HttpResponseForbidden("Invalid status.")
    application.status = status
    application.save(update_fields=["status"])
    messages.success(request, f"Application {status.lower()}.")
    return redirect("students:admission_detail", pk=application.pk)


def admission_register(request, pk):
    """Register an approved application as a student."""
    application = get_object_or_404(AdmissionApplication, pk=pk)
    if application.status != AdmissionApplication.Status.APPROVED:
        messages.error(request, "Only approved applications can be registered.")
        return redirect("students:admission_detail", pk=application.pk)
    student = register_student_from_application(application, request.user)
    messages.success(request, f"Student {student.get_full_name} registered successfully.")
    return redirect("students:detail", pk=student.pk)
