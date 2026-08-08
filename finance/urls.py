"""URL configuration for the finance application."""

from django.urls import path

from . import views

app_name = "finance"

urlpatterns = [
    path("", views.FinanceIndexView.as_view(), name="index"),
    path("export/", views.finance_export, name="export"),
    path("fee-items/", views.FeeItemListView.as_view(), name="fee_item_list"),
    path("fee-items/add/", views.FeeItemCreateView.as_view(), name="fee_item_add"),
    path("fee-items/<int:pk>/edit/", views.FeeItemUpdateView.as_view(), name="fee_item_edit"),
    path("fee-items/<int:pk>/toggle/", views.FeeItemToggleView.as_view(), name="fee_item_toggle"),
    path("invoices/", views.InvoiceListView.as_view(), name="invoice_list"),
    path("invoices/add/", views.invoice_create, name="invoice_add"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("payments/", views.PaymentListView.as_view(), name="payment_list"),
    path("expenses/", views.ExpenseListView.as_view(), name="expense_list"),
    path("expenses/add/", views.ExpenseCreateView.as_view(), name="expense_add"),
    path("expenses/<int:pk>/edit/", views.ExpenseUpdateView.as_view(), name="expense_edit"),
]
