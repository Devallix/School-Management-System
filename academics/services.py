"""Business services for the academics application."""

from .models import AcademicYear, Term


def get_current_academic_year():
    """Return the active academic year, falling back to the latest one."""
    return AcademicYear.objects.filter(is_current=True).first() or AcademicYear.objects.first()


def get_current_term():
    """Return the current term, falling back to the latest term."""
    current = Term.objects.filter(is_current=True).first()
    if current:
        return current
    return Term.objects.select_related("academic_year").order_by("-academic_year__start_date", "-start_date").first()
