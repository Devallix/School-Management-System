"""Admin registrations for the finance application."""

from django.contrib import admin

from .models import Expense, FeeInvoice, FeeItem, Payment


@admin.register(FeeItem)
class FeeItemAdmin(admin.ModelAdmin):
    list_display = ("name", "amount", "academic_year", "is_required", "is_active")
    list_filter = ("academic_year", "is_required")


@admin.register(FeeInvoice)
class FeeInvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "student", "academic_year", "total_amount", "amount_paid", "due_date")
    list_filter = ("academic_year",)
    search_fields = ("invoice_number", "student__first_name", "student__last_name")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("invoice", "amount", "method", "paid_on", "recorded_by")
    list_filter = ("method", "paid_on")


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "amount", "expense_date", "recorded_by")
    list_filter = ("category", "expense_date")
