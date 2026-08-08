"""Views for the finance application."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, TemplateView

from academics.models import AcademicYear
from core.mixins import EBSPermissionMixin, EBSMSCreateView, EBSMSListView, EBSMSUpdateView, ToggleActiveView
from core.services import export_csv_response

from .forms import ExpenseForm, FeeItemForm, InvoiceCreateForm, PaymentForm
from .models import Expense, FeeInvoice, FeeItem, Payment
from .services import create_invoice, finance_summary, record_payment


class FinanceIndexView(LoginRequiredMixin, EBSPermissionMixin, TemplateView):
    template_name = "finance/index.html"
    permission_required = "finance.view_feeinvoice"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = finance_summary()
        context["recent_payments"] = Payment.objects.select_related("invoice", "invoice__student").all()[:10]
        context["page_title"] = "Finance"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Finance", None)]
        return context


class FeeItemListView(EBSMSListView):
    model = FeeItem
    template_name = "core/list.html"
    search_fields = ("name", "description")
    module_name = "Fee Items"
    add_url_name = "finance:fee_item_add"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Fee Items", None),)
    columns = (
        ("Fee", "name"),
        ("Amount (GHS)", "amount"),
        ("Year", "academic_year"),
        ("Required", "is_required"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "finance:fee_item_edit", "toggle": "finance:fee_item_toggle"}


class FeeItemCreateView(EBSMSCreateView):
    model = FeeItem
    form_class = FeeItemForm
    template_name = "core/form.html"
    success_url = reverse_lazy("finance:fee_item_list")
    module_name = "Fee Item"
    module_url_name = "finance:fee_item_list"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Fee Items", None),)


class FeeItemUpdateView(EBSMSUpdateView):
    model = FeeItem
    form_class = FeeItemForm
    template_name = "core/form.html"
    success_url = reverse_lazy("finance:fee_item_list")
    module_name = "Fee Item"
    module_url_name = "finance:fee_item_list"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Fee Items", None),)


class FeeItemToggleView(ToggleActiveView):
    model = FeeItem
    module_name = "Fee Item"
    list_url_name = "finance:fee_item_list"


class InvoiceListView(LoginRequiredMixin, ListView):
    model = FeeInvoice
    template_name = "finance/invoice_list.html"
    context_object_name = "invoices"
    paginate_by = 20

    def get_queryset(self):
        qs = FeeInvoice.objects.select_related("student", "academic_year").all()
        status = self.request.GET.get("status", "")
        year_pk = self.request.GET.get("academic_year", "")
        if status:
            matching = [i.pk for i in qs if i.status == status]
            qs = qs.filter(pk__in=matching)
        if year_pk:
            qs = qs.filter(academic_year_id=year_pk)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_filter"] = self.request.GET.get("status", "")
        context["year_filter"] = self.request.GET.get("academic_year", "")
        context["years"] = AcademicYear.objects.all().order_by("-name")
        context["page_title"] = "Invoices"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Finance", "finance:index"), ("Invoices", None)]
        return context


def invoice_create(request):
    """Create an invoice for a student, optionally choosing fee items."""
    form = InvoiceCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.cleaned_data["student"]
        academic_year = form.cleaned_data["academic_year"]
        existing = FeeInvoice.objects.filter(student=student, academic_year=academic_year).first()
        if existing:
            messages.info(request, f"An invoice already exists for {student} in {academic_year}.")
            return redirect("finance:invoice_detail", pk=existing.pk)
        try:
            invoice = create_invoice(
                student=student,
                academic_year=academic_year,
                fee_items=form.cleaned_data.get("fee_items"),
                notes=form.cleaned_data["notes"],
                user=request.user,
            )
            messages.success(request, f"Invoice {invoice.invoice_number} created for {invoice.student}.")
            return redirect("finance:invoice_detail", pk=invoice.pk)
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Create Invoice",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Finance", "finance:index"),
                ("Invoices", "finance:invoice_list"),
                ("Create Invoice", None),
            ],
        },
    )


def invoice_detail(request, pk):
    """Show an invoice with its payments and a record-payment form."""
    invoice = get_object_or_404(
        FeeInvoice.objects.select_related("student", "academic_year"),
        pk=pk,
    )
    payment_form = PaymentForm(request.POST or None)
    if request.method == "POST" and payment_form.is_valid():
        try:
            payment = record_payment(
                invoice=invoice,
                amount=payment_form.cleaned_data["amount"],
                method=payment_form.cleaned_data["method"],
                reference=payment_form.cleaned_data["reference"],
                paid_by=payment_form.cleaned_data["paid_by"],
                user=request.user,
            )
            messages.success(request, f"Payment of GHS {payment.amount} recorded.")
            return redirect("finance:invoice_detail", pk=invoice.pk)
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(
        request,
        "finance/invoice_detail.html",
        {
            "invoice": invoice,
            "payments": invoice.payments.select_related("recorded_by").all(),
            "payment_form": payment_form,
            "page_title": f"Invoice {invoice.invoice_number}",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Finance", "finance:index"),
                ("Invoices", "finance:invoice_list"),
                (invoice.invoice_number, None),
            ],
        },
    )


class PaymentListView(EBSMSListView):
    model = Payment
    template_name = "core/list.html"
    search_fields = ("invoice__invoice_number", "reference", "paid_by", "invoice__student__first_name", "invoice__student__last_name")
    module_name = "Payments"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Payments", None),)
    columns = (
        ("Invoice", "invoice"),
        ("Student", "invoice.student.get_full_name"),
        ("Amount (GHS)", "amount"),
        ("Method", "get_method_display"),
        ("Date", "paid_on"),
        ("Recorded By", "recorded_by"),
    )


class ExpenseListView(EBSMSListView):
    model = Expense
    template_name = "core/list.html"
    search_fields = ("title", "description")
    module_name = "Expenses"
    add_url_name = "finance:expense_add"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Expenses", None),)
    columns = (
        ("Title", "title"),
        ("Category", "get_category_display"),
        ("Amount (GHS)", "amount"),
        ("Date", "expense_date"),
        ("Recorded By", "recorded_by"),
    )
    row_urls = {"edit": "finance:expense_edit"}


class ExpenseCreateView(EBSMSCreateView):
    model = Expense
    form_class = ExpenseForm
    template_name = "core/form.html"
    success_url = reverse_lazy("finance:expense_list")
    module_name = "Expense"
    module_url_name = "finance:expense_list"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Expenses", None),)


class ExpenseUpdateView(EBSMSUpdateView):
    model = Expense
    form_class = ExpenseForm
    template_name = "core/form.html"
    success_url = reverse_lazy("finance:expense_list")
    module_name = "Expense"
    module_url_name = "finance:expense_list"
    extra_breadcrumbs = (("Finance", "finance:index"), ("Expenses", None),)


def finance_export(request):
    """Export payments as CSV."""
    qs = Payment.objects.select_related("invoice", "invoice__student")
    rows = [
        [
            p.invoice.invoice_number,
            p.invoice.student.get_full_name,
            p.amount,
            p.get_method_display(),
            p.reference,
            p.paid_by,
            p.paid_on,
        ]
        for p in qs
    ]
    return export_csv_response("payments.csv", ["Invoice", "Student", "Amount", "Method", "Reference", "Paid By", "Date"], rows)
