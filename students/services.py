"""Business services for the students application."""

import datetime as _datetime

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from core.models import AuditLog, Notification
from core.services import generate_sequential_number, notify_role

from .models import AdmissionApplication, Guardian, Student, StudentEnrollment, StudentGuardian, StudentSubject


def _next_sequence(model, prefix: str, year: int) -> str:
    """Compute the next sequential number for a given prefix and year."""
    last = (
        model.objects.filter(applicant_number__startswith=f"{prefix}-{year}-")
        .order_by("-applicant_number")
        .values_list("applicant_number", flat=True)
        .first()
    )
    last_number = int(last.rsplit("-", 1)[-1]) if last else 0
    return generate_sequential_number(prefix, year, last_number)


def generate_admission_number() -> str:
    """Generate the next student admission number from the configured scheme."""
    from settings_app.models import AdmissionNumberConfig

    config = AdmissionNumberConfig.get()
    year = timezone.localdate().year
    pattern = (config.prefix + "-") if config.prefix else ""
    if config.include_year:
        pattern += f"{year}-"
    last = (
        Student.objects.filter(admission_number__startswith=pattern)
        .order_by("-admission_number")
        .values_list("admission_number", flat=True)
        .first()
    )
    last_number = config.starting_number - 1
    if last:
        try:
            last_number = int(last.rsplit("-", 1)[-1])
        except ValueError:
            pass
    return config.format_number(last_number + 1, year)


def generate_applicant_number() -> str:
    """Generate the next admission applicant number, e.g. APP-2026-0001."""
    year = timezone.localdate().year
    return _next_sequence(AdmissionApplication, "APP", year)


@transaction.atomic
def register_student_from_application(application: AdmissionApplication, user) -> Student:
    """Approve + register an application, creating the student and enrollment."""
    if application.status != AdmissionApplication.Status.APPROVED:
        raise ValueError("Only approved applications can be registered.")

    student = Student.objects.create(
        admission_number=generate_admission_number(),
        first_name=application.first_name,
        last_name=application.last_name,
        gender=application.gender,
        date_of_birth=application.date_of_birth,
        address=application.address,
        phone_number=application.phone_number,
        email=application.email,
        enrolled_on=timezone.localdate(),
    )
    enroll_student(student, application.requested_class)
    application.status = AdmissionApplication.Status.COMPLETED
    application.save(update_fields=["status"])

    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="Student",
        object_id=student.pk,
        description=f"Registered student {student} from application.",
    )
    for role_name in ("Principal", "Assistant Principal", "Bursar"):
        notify_role(
            role_name=role_name,
            title="New student registered",
            message=f"{student} admitted into {application.requested_class} ({application.requested_class.level}).",
            notification_type=Notification.Type.INFO,
            link=f"/students/{student.pk}/",
        )
    attach_guardian_from_application(application, student)
    return student


def _parse_guardian_name(full_name: str) -> tuple[str, str]:
    """Split a full guardian name into first and last name."""
    parts = full_name.strip().split()
    first = parts[0] if parts else ""
    last = " ".join(parts[1:]) if len(parts) > 1 else ""
    return first, last


def attach_guardian_from_application(application: AdmissionApplication, student: Student) -> StudentGuardian | None:
    """Link the application's guardian to the student as the primary contact."""
    name = (application.guardian_name or "").strip()
    if not name:
        return None
    return create_or_link_guardian(student, name, application.guardian_phone, StudentGuardian.Relationship.GUARDIAN)


def create_or_link_guardian(
    student: Student,
    full_name: str,
    phone_number: str,
    relationship: str,
    is_primary: bool = True,
) -> StudentGuardian:
    """Find or create a guardian and link it to the student."""
    first_name, last_name = _parse_guardian_name(full_name)
    phone = (phone_number or "").strip()

    guardian = (
        Guardian.objects.filter(first_name__iexact=first_name, last_name__iexact=last_name)
        .filter(Q(phone_number=phone) | Q(phone_number=""))
        .first()
        if phone
        else Guardian.objects.filter(first_name__iexact=first_name, last_name__iexact=last_name).first()
    )
    if not guardian:
        guardian = Guardian.objects.create(first_name=first_name, last_name=last_name, phone_number=phone)

    if is_primary:
        student.guardians_links.filter(is_primary=True).update(is_primary=False)

    link, created = StudentGuardian.objects.get_or_create(
        student=student,
        guardian=guardian,
        defaults={"relationship": relationship, "is_primary": is_primary},
    )
    if not created:
        link.relationship = relationship
        if is_primary:
            link.is_primary = True
        link.save(update_fields=["relationship", "is_primary"])
    return link


def import_students_from_excel(uploaded_file, class_room=None, academic_year=None, term=None) -> tuple[int, list[str]]:
    """Import students from an uploaded .xlsx workbook.

    The first row must be a header row. Required columns: First Name, Last Name.
    Optional columns: Other Names, Gender (M/F), Date of Birth, Admission Number,
    Nationality, Religion, Address.

    When ``class_room`` is given, each student is enrolled into that class for the
    given ``academic_year`` (or the current year when ``academic_year`` is omitted)
    and the given ``term`` (when provided). Students whose admission number already
    exists are reused instead of duplicated.

    Returns ``(imported_count, errors)`` where each error is a human-readable
    message for a skipped row.
    """
    from openpyxl import load_workbook

    wb = load_workbook(uploaded_file, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("The workbook is empty.")

    headers = [str(header).strip().lower().replace(" ", "_") if header is not None else "" for header in rows[0]]
    empty_headers = sum(1 for h in headers if h)
    if empty_headers < 2:
        raise ValueError("The workbook must have a header row with at least 'First Name' and 'Last Name'.")

    def column(*names: str):
        for i, header in enumerate(headers):
            if header in names:
                return i
        return None

    columns = {
        "first_name": column("first_name"),
        "last_name": column("last_name"),
        "other_names": column("other_names"),
        "gender": column("gender"),
        "date_of_birth": column("date_of_birth", "dob"),
        "admission_number": column("admission_number", "admission_no"),
        "nationality": column("nationality"),
        "religion": column("religion"),
        "address": column("address"),
    }
    if columns["first_name"] is None or columns["last_name"] is None:
        raise ValueError("The workbook must have 'First Name' and 'Last Name' columns.")

    gender_map = {
        "m": Student.Gender.MALE,
        "male": Student.Gender.MALE,
        "f": Student.Gender.FEMALE,
        "female": Student.Gender.FEMALE,
        "o": Student.Gender.OTHER,
        "other": Student.Gender.OTHER,
    }

    def cell(row, key):
        index = columns[key]
        if index is None:
            return ""
        value = row[index]
        if value is None:
            return ""
        return str(value).strip()

    def parse_date(value: str):
        if not value:
            return None
        candidates = [value[:10]]
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
            try:
                return _datetime.datetime.strptime(candidates[0], fmt).date()
            except ValueError:
                continue
        raise ValueError(f"invalid date '{value}' (use YYYY-MM-DD)")

    imported = 0
    errors = []
    for row_number, row in enumerate(rows[1:], start=2):
        if all(value in (None, "") for value in row):
            continue
        try:
            first_name = cell(row, "first_name")
            last_name = cell(row, "last_name")
            if not first_name or not last_name:
                raise ValueError("First Name and Last Name are required.")

            gender_raw = cell(row, "gender").lower()
            gender = gender_map.get(gender_raw, "")
            if gender_raw and not gender:
                raise ValueError(f"unknown gender '{cell(row, 'gender')}'")

            date_of_birth = parse_date(cell(row, "date_of_birth"))
            admission_number = cell(row, "admission_number")

            student = None
            if admission_number:
                student = Student.objects.filter(admission_number__iexact=admission_number).first()

            if student is None:
                student = Student.objects.create(
                    admission_number=admission_number,
                    first_name=first_name,
                    last_name=last_name,
                    other_names=cell(row, "other_names"),
                    gender=gender,
                    date_of_birth=date_of_birth,
                    nationality=cell(row, "nationality"),
                    religion=cell(row, "religion"),
                    address=cell(row, "address"),
                )
            if class_room is not None:
                enroll_student(student, class_room, academic_year, term)
            imported += 1
        except Exception as exc:
            errors.append(f"Row {row_number}: {exc}")

    return imported, errors


@transaction.atomic
@transaction.atomic
def enroll_student(student: Student, class_room, academic_year=None, term=None) -> StudentEnrollment:
    """Create a new enrollment, closing any previous current one."""
    from academics.services import get_current_academic_year

    if academic_year is None:
        academic_year = get_current_academic_year()
    if academic_year is None:
        raise ValueError("No academic year exists yet. Create one first.")

    StudentEnrollment.objects.filter(student=student, academic_year=academic_year).delete()
    StudentEnrollment.objects.filter(student=student, is_current=True).update(is_current=False)
    enrollment = StudentEnrollment.objects.create(
        student=student,
        academic_year=academic_year,
        class_room=class_room,
        term=term,
        is_current=True,
    )
    student.enrolled_on = timezone.localdate()
    student.save(update_fields=["enrolled_on"])

    for subject in class_room.subjects.all():
        StudentSubject.objects.get_or_create(
            student=student,
            subject=subject,
            academic_year=academic_year,
        )

    return enrollment


@transaction.atomic
def link_guardian(student: Student, guardian: Guardian, relationship: str, is_primary: bool = False) -> StudentGuardian:
    """Attach a guardian to a student, optionally as the primary contact."""
    if is_primary:
        StudentGuardian.objects.filter(student=student, is_primary=True).update(is_primary=False)
    return StudentGuardian.objects.create(
        student=student,
        guardian=guardian,
        relationship=relationship,
        is_primary=is_primary,
    )
