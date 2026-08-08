"""Business services for the teachers application."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.models import AuditLog

from .models import Teacher, TeacherClassAssignment, TeacherSubjectAssignment


def generate_employee_number() -> str:
    """Generate the next teacher employee number from the configured scheme."""
    from settings_app.models import EmployeeNumberConfig

    config = EmployeeNumberConfig.get()
    year = timezone.localdate().year
    pattern = (config.prefix + "-") if config.prefix else ""
    if config.include_year:
        pattern += f"{year}-"
    last = (
        Teacher.objects.filter(employee_number__startswith=pattern)
        .order_by("-employee_number")
        .values_list("employee_number", flat=True)
        .first()
    )
    last_number = config.starting_number - 1
    if last:
        try:
            last_number = int(last.rsplit("-", 1)[-1])
        except ValueError:
            pass
    return config.format_number(last_number + 1, year)


@transaction.atomic
def assign_class(teacher: Teacher, class_room, academic_year, is_form_teacher: bool = False) -> TeacherClassAssignment:
    """Assign a teacher to a class for an academic year.

    Multiple teachers may be assigned to the same class, but a single
    teacher cannot be assigned to the same class twice in one year.
    """
    if TeacherClassAssignment.objects.filter(teacher=teacher, class_room=class_room, academic_year=academic_year).exists():
        raise ValidationError(f"{teacher} is already assigned to {class_room} for {academic_year}.")
    assignment = TeacherClassAssignment.objects.create(
        teacher=teacher,
        class_room=class_room,
        academic_year=academic_year,
        is_form_teacher=is_form_teacher,
    )
    if is_form_teacher:
        TeacherClassAssignment.objects.filter(class_room=class_room, academic_year=academic_year).exclude(pk=assignment.pk).update(is_form_teacher=False)
        Teacher.objects.filter(pk=teacher.pk).update(is_form_teacher=True)
    return assignment


@transaction.atomic
def assign_subject(teacher: Teacher, subject, academic_year) -> TeacherSubjectAssignment:
    """Assign a teacher to teach a subject in an academic year."""
    assignment, created = TeacherSubjectAssignment.objects.get_or_create(
        teacher=teacher,
        subject=subject,
        academic_year=academic_year,
    )
    if not created:
        raise ValidationError(f"{teacher} already teaches {subject} in {academic_year}.")
    return assignment
