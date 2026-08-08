"""Business services for the library application."""

from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from core.models import AuditLog
from core.services import generate_sequential_number

from .models import Book, BookInventory, BookIssue, LibraryFine, LibraryMember

DAILY_FINE_RATE = 0.50
FINE_GRACE_DAYS = 1
MAX_FINE_DAYS = 60
DEFAULT_LOAN_DAYS = 14


def _next_membership_number() -> str:
    year = timezone.localdate().year
    last = (
        LibraryMember.objects.filter(membership_number__startswith=f"LBM-{year}-")
        .order_by("-membership_number")
        .values_list("membership_number", flat=True)
        .first()
    )
    last_number = int(last.rsplit("-", 1)[-1]) if last else 0
    return generate_sequential_number("LBM", year, last_number)


def _next_copy_code(book: Book) -> str:
    prefix = "".join(ch for ch in (book.title.split()[0].upper() if book.title else "BK") if ch.isalnum())
    return f"{prefix}-{book.inventory.count() + 1:03d}"


@transaction.atomic
def register_member(*, member_type: str, student=None, teacher=None, expiry_months: int = 12, user=None) -> LibraryMember:
    """Register a student or teacher as a library member, reusing an existing membership."""
    if member_type == LibraryMember.MemberType.STUDENT:
        if student is None:
            raise ValueError("A student is required to register a student member.")
        existing = LibraryMember.objects.filter(
            member_type=LibraryMember.MemberType.STUDENT, student=student
        ).first()
    else:
        if teacher is None:
            raise ValueError("A teacher is required to register a teacher member.")
        existing = LibraryMember.objects.filter(
            member_type=LibraryMember.MemberType.TEACHER, teacher=teacher
        ).first()
    if existing:
        return existing
    member = LibraryMember.objects.create(
        membership_number=_next_membership_number(),
        member_type=member_type,
        student=student,
        teacher=teacher,
        joined_on=date.today(),
        expiry_date=date.today() + timedelta(days=expiry_months * 30),
    )
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="LibraryMember",
        object_id=member.pk,
        description=f"Registered library member {member}.",
    )
    return member


@transaction.atomic
def add_book_copy(*, book: Book, acquisition_date=None, condition: str = "", user=None) -> BookInventory:
    """Add a new physical copy of a book and update its copy counts."""
    copy = BookInventory.objects.create(
        book=book,
        copy_code=_next_copy_code(book),
        acquisition_date=acquisition_date or date.today(),
        condition=condition,
    )
    book.total_copies += 1
    book.available_copies += 1
    book.save(update_fields=["total_copies", "available_copies", "updated_at"])
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="BookInventory",
        object_id=copy.pk,
        description=f"Added copy {copy.copy_code} of '{book.title}'.",
    )
    return copy


@transaction.atomic
def issue_book(*, copy: BookInventory, member: LibraryMember, due_days: int = DEFAULT_LOAN_DAYS, user=None) -> BookIssue:
    """Issue an available book copy to a member."""
    if member.expiry_date and member.expiry_date < date.today():
        raise ValueError(f"Membership for {member} has expired.")
    if copy.status != BookInventory.Status.AVAILABLE:
        raise ValueError(f"Copy {copy.copy_code} is not available for issue.")
    issue = BookIssue.objects.create(
        inventory_copy=copy,
        member=member,
        issued_on=date.today(),
        due_date=date.today() + timedelta(days=due_days),
        issued_by=user,
    )
    copy.status = BookInventory.Status.ISSUED
    copy.save(update_fields=["status", "updated_at"])
    book = copy.book
    book.available_copies = max(0, book.available_copies - 1)
    book.save(update_fields=["available_copies", "updated_at"])
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="BookIssue",
        object_id=issue.pk,
        description=f"Issued '{book.title}' ({copy.copy_code}) to {member}.",
    )
    return issue


def calculate_fine(
    issue: BookIssue,
    daily_rate: float = DAILY_FINE_RATE,
    grace_days: int = FINE_GRACE_DAYS,
    max_days: int = MAX_FINE_DAYS,
) -> float:
    """Calculate the fine for an overdue issue, honouring a grace period and a cap."""
    charged = max(0, issue.days_overdue - grace_days)
    charged = min(charged, max_days)
    return round(charged * daily_rate, 2)


@transaction.atomic
def return_book(*, issue: BookIssue, user=None, mark_lost: bool = False):
    """Return a book copy, optionally marking it lost, and raise an overdue fine."""
    if issue.status == BookIssue.Status.RETURNED:
        raise ValueError("This book copy has already been returned.")
    issue.status = BookIssue.Status.LOST if mark_lost else BookIssue.Status.RETURNED
    issue.returned_on = date.today()
    issue.returned_by = user
    issue.save(update_fields=["status", "returned_on", "returned_by", "updated_at"])

    copy = issue.inventory_copy
    book = copy.book
    if mark_lost:
        copy.status = BookInventory.Status.LOST
    else:
        copy.status = BookInventory.Status.AVAILABLE
        book.available_copies += 1
        book.save(update_fields=["available_copies", "updated_at"])
    copy.save(update_fields=["status", "updated_at"])

    fine = None
    if not mark_lost and issue.days_overdue > 0:
        amount = calculate_fine(issue)
        if amount > 0:
            fine = LibraryFine.objects.create(issue=issue, amount=amount, reason="Overdue return")
            AuditLog.record(
                user=user,
                action=AuditLog.Action.CREATE,
                model_name="LibraryFine",
                object_id=fine.pk,
                description=f"Fine of GHS {amount} for overdue return of '{book.title}'.",
            )
    AuditLog.record(
        user=user,
        action=AuditLog.Action.UPDATE,
        model_name="BookIssue",
        object_id=issue.pk,
        description=f"{'Marked lost' if mark_lost else 'Returned'} '{book.title}' ({copy.copy_code}).",
    )
    return issue, fine


@transaction.atomic
def pay_fine(*, fine: LibraryFine, user=None) -> None:
    """Mark a library fine as paid."""
    if fine.is_paid:
        return
    fine.is_paid = True
    fine.paid_on = date.today()
    fine.save(update_fields=["is_paid", "paid_on", "updated_at"])
    AuditLog.record(
        user=user,
        action=AuditLog.Action.UPDATE,
        model_name="LibraryFine",
        object_id=fine.pk,
        description=f"Paid fine of GHS {fine.amount} for {fine.issue}.",
    )


def library_summary() -> dict:
    """Return headline figures for the library dashboard."""
    from django.db.models import Sum

    totals = Book.objects.filter(is_active=True).aggregate(
        total=Sum("total_copies"), available=Sum("available_copies")
    )
    open_issues = BookIssue.objects.filter(status__in=[BookIssue.Status.ISSUED, BookIssue.Status.OVERDUE])
    overdue = sum(1 for issue in open_issues if issue.days_overdue > 0)
    fines_pending = LibraryFine.objects.filter(is_paid=False).aggregate(total=Sum("amount"))["total"] or 0
    return {
        "total_books": int(totals["total"] or 0),
        "available": int(totals["available"] or 0),
        "issued": open_issues.count(),
        "overdue": overdue,
        "members": LibraryMember.objects.filter(is_active=True).count(),
        "fines_pending": float(fines_pending),
    }
