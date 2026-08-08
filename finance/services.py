"""Business services for the finance application."""

from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from core.models import AuditLog, Notification
from core.services import generate_sequential_number, notify_role

from .models import Expense, FeeInvoice, FeeItem, Payment


def _next_invoice_number() -> str:
    year = timezone.localdate().year
    last = (
        FeeInvoice.objects.filter(invoice_number__startswith=f"INV-{year}-")
        .order_by("-invoice_number")
        .values_list("invoice_number", flat=True)
        .first()
    )
    last_number = int(last.rsplit("-", 1)[-1]) if last else 0
    return generate_sequential_number("INV", year, last_number)


@transaction.atomic
def create_invoice(*, student, academic_year, fee_items=None, due_days=30, notes="", user=None) -> FeeInvoice:
    """Create (or refresh) an invoice for a student covering the given fee items."""
    if not fee_items:
        fee_items = list(FeeItem.objects.filter(academic_year=academic_year, is_required=True, is_active=True))
    if not fee_items:
        raise ValueError("No fee items found for the selected academic year.")
    total = sum((item.amount for item in fee_items), start=0)
    invoice, created = FeeInvoice.objects.update_or_create(
        student=student,
        academic_year=academic_year,
        defaults={
            "total_amount": total,
            "due_date": date.today() + timedelta(days=due_days),
            "notes": notes,
        },
    )
    invoice.fee_items.set(fee_items)
    if created:
        invoice.invoice_number = _next_invoice_number()
        invoice.save(update_fields=["invoice_number"])
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE if created else AuditLog.Action.UPDATE,
        model_name="FeeInvoice",
        object_id=invoice.pk,
        description=f"Invoice {invoice.invoice_number} for {student}: GHS {total}.",
    )
    return invoice


@transaction.atomic
def record_payment(*, invoice: FeeInvoice, amount, method: str, reference="", paid_by="", user=None) -> Payment:
    """Record a payment against an invoice and update the paid amount."""
    if amount <= 0:
        raise ValueError("Payment amount must be positive.")
    remaining = invoice.balance
    if amount > remaining:
        raise ValueError(f"Payment exceeds the outstanding balance of GHS {remaining}.")
    payment = Payment.objects.create(
        invoice=invoice,
        amount=amount,
        method=method,
        reference=reference,
        paid_by=paid_by,
        recorded_by=user,
    )
    invoice.amount_paid = invoice.amount_paid + amount
    invoice.save(update_fields=["amount_paid"])
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="Payment",
        object_id=payment.pk,
        description=f"Payment of GHS {amount} on {invoice.invoice_number}.",
    )
    notify_role(
        role_name="Principal",
        title="Payment received",
        message=f"GHS {amount} received for {invoice.student} on invoice {invoice.invoice_number}.",
        notification_type=Notification.Type.SUCCESS,
        link=f"/finance/invoices/{invoice.pk}/",
    )
    notify_role(
        role_name="Assistant Principal",
        title="Payment received",
        message=f"GHS {amount} received for {invoice.student} on invoice {invoice.invoice_number}.",
        notification_type=Notification.Type.SUCCESS,
        link=f"/finance/invoices/{invoice.pk}/",
    )
    return payment


def finance_summary(academic_year=None) -> dict:
    """Return collection and expense totals for a period."""
    from django.db.models import Sum

    payments = Payment.objects.all()
    expenses = Expense.objects.all()
    if academic_year:
        payments = payments.filter(invoice__academic_year=academic_year)
        expenses = expenses.filter(expense_date__gte=academic_year.start_date, expense_date__lte=academic_year.end_date)
    collected = payments.aggregate(total=Sum("amount"))["total"] or 0
    spent = expenses.aggregate(total=Sum("amount"))["total"] or 0
    balance = collected - spent
    return {
        "collected": float(collected),
        "spent": float(spent),
        "balance": float(balance),
        "payment_count": payments.count(),
        "expense_count": expenses.count(),
    }
