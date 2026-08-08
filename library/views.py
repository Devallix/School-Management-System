"""Views for the library application."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView

from core.mixins import EBSPermissionMixin, EBSMSCreateView, EBSMSListView, EBSMSUpdateView, ToggleActiveView
from core.services import export_csv_response

from .forms import (
    AuthorForm,
    BookCategoryForm,
    BookForm,
    BookInventoryForm,
    BookIssueForm,
    LibraryMemberForm,
    PublisherForm,
)
from .models import Author, Book, BookCategory, BookInventory, BookIssue, LibraryFine, LibraryMember, Publisher
from .services import add_book_copy, calculate_fine, issue_book, library_summary, pay_fine, register_member, return_book


class LibraryIndexView(LoginRequiredMixin, EBSPermissionMixin, TemplateView):
    template_name = "library/index.html"
    permission_required = "library.view_book"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = library_summary()
        context["recent_issues"] = (
            BookIssue.objects.select_related("inventory_copy__book", "member").order_by("-issued_on")[:8]
        )
        context["page_title"] = "Library"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Library", None)]
        return context


class CatalogueListView(LoginRequiredMixin, ListView):
    """Catalogue card grid with search and category filtering."""

    model = Book
    template_name = "library/catalogue.html"
    context_object_name = "books"
    paginate_by = 12

    def get_queryset(self):
        qs = Book.objects.select_related("category", "publisher").prefetch_related("authors").filter(is_active=True)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(isbn__icontains=q)
                | Q(authors__first_name__icontains=q)
                | Q(authors__last_name__icontains=q)
            ).distinct()
        category = self.request.GET.get("category", "").strip()
        if category:
            qs = qs.filter(category_id=category)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        context["category_filter"] = self.request.GET.get("category", "").strip()
        context["categories"] = BookCategory.objects.filter(is_active=True).order_by("name")
        context["page_title"] = "Book Catalogue"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Library", "library:index"), ("Catalogue", None)]
        return context


class BookDetailView(LoginRequiredMixin, DetailView):
    model = Book
    template_name = "library/book_detail.html"
    context_object_name = "book"

    def get_queryset(self):
        return Book.objects.select_related("category", "publisher").prefetch_related("authors", "inventory", "inventory__issues__member")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.object.title
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Library", "library:index"),
            ("Catalogue", "library:catalogue"),
            (self.object.title, None),
        ]
        return context


class BookCreateView(EBSMSCreateView):
    model = Book
    form_class = BookForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:catalogue")
    module_name = "Book"
    module_url_name = "library:catalogue"
    extra_breadcrumbs = (("Library", "library:index"), ("Catalogue", "library:catalogue"))


class BookUpdateView(EBSMSUpdateView):
    model = Book
    form_class = BookForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:catalogue")
    module_name = "Book"
    module_url_name = "library:catalogue"
    extra_breadcrumbs = (("Library", "library:index"), ("Catalogue", "library:catalogue"))


class BookToggleView(ToggleActiveView):
    model = Book
    module_name = "Book"
    list_url_name = "library:catalogue"


class BookCategoryListView(EBSMSListView):
    model = BookCategory
    template_name = "core/list.html"
    search_fields = ("name", "description")
    module_name = "Book Categories"
    add_url_name = "library:category_add"
    extra_breadcrumbs = (("Library", "library:index"),)
    columns = (
        ("Name", "name"),
        ("Description", "description"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "library:category_edit", "toggle": "library:category_toggle"}


class BookCategoryCreateView(EBSMSCreateView):
    model = BookCategory
    form_class = BookCategoryForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:category_list")
    module_name = "Book Category"
    module_url_name = "library:category_list"
    extra_breadcrumbs = (("Library", "library:index"), ("Book Categories", "library:category_list"))


class BookCategoryUpdateView(EBSMSUpdateView):
    model = BookCategory
    form_class = BookCategoryForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:category_list")
    module_name = "Book Category"
    module_url_name = "library:category_list"
    extra_breadcrumbs = (("Library", "library:index"), ("Book Categories", "library:category_list"))


class BookCategoryToggleView(ToggleActiveView):
    model = BookCategory
    module_name = "Book Category"
    list_url_name = "library:category_list"


class AuthorListView(EBSMSListView):
    model = Author
    template_name = "core/list.html"
    search_fields = ("first_name", "last_name", "nationality")
    module_name = "Authors"
    add_url_name = "library:author_add"
    extra_breadcrumbs = (("Library", "library:index"),)
    columns = (
        ("Name", "get_full_name"),
        ("Nationality", "nationality"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "library:author_edit", "toggle": "library:author_toggle"}


class AuthorCreateView(EBSMSCreateView):
    model = Author
    form_class = AuthorForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:author_list")
    module_name = "Author"
    module_url_name = "library:author_list"
    extra_breadcrumbs = (("Library", "library:index"), ("Authors", "library:author_list"))


class AuthorUpdateView(EBSMSUpdateView):
    model = Author
    form_class = AuthorForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:author_list")
    module_name = "Author"
    module_url_name = "library:author_list"
    extra_breadcrumbs = (("Library", "library:index"), ("Authors", "library:author_list"))


class AuthorToggleView(ToggleActiveView):
    model = Author
    module_name = "Author"
    list_url_name = "library:author_list"


class PublisherListView(EBSMSListView):
    model = Publisher
    template_name = "core/list.html"
    search_fields = ("name", "address")
    module_name = "Publishers"
    add_url_name = "library:publisher_add"
    extra_breadcrumbs = (("Library", "library:index"),)
    columns = (
        ("Name", "name"),
        ("Address", "address"),
        ("Phone", "phone_number"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "library:publisher_edit", "toggle": "library:publisher_toggle"}


class PublisherCreateView(EBSMSCreateView):
    model = Publisher
    form_class = PublisherForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:publisher_list")
    module_name = "Publisher"
    module_url_name = "library:publisher_list"
    extra_breadcrumbs = (("Library", "library:index"), ("Publishers", "library:publisher_list"))


class PublisherUpdateView(EBSMSUpdateView):
    model = Publisher
    form_class = PublisherForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:publisher_list")
    module_name = "Publisher"
    module_url_name = "library:publisher_list"
    extra_breadcrumbs = (("Library", "library:index"), ("Publishers", "library:publisher_list"))


class PublisherToggleView(ToggleActiveView):
    model = Publisher
    module_name = "Publisher"
    list_url_name = "library:publisher_list"


class InventoryListView(LoginRequiredMixin, ListView):
    model = BookInventory
    template_name = "library/inventory_list.html"
    context_object_name = "copies"
    paginate_by = 20

    def get_queryset(self):
        qs = BookInventory.objects.select_related("book").all()
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(copy_code__icontains=q) | Q(book__title__icontains=q))
        status = self.request.GET.get("status", "").strip()
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        context["status_filter"] = self.request.GET.get("status", "").strip()
        context["page_title"] = "Book Copies"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Library", "library:index"), ("Book Copies", None)]
        return context


def inventory_add(request):
    """Add a physical copy of a book to the catalogue."""
    form = BookInventoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        copy = add_book_copy(
            book=form.cleaned_data["book"],
            acquisition_date=form.cleaned_data["acquisition_date"],
            condition=form.cleaned_data["condition"],
            user=request.user,
        )
        messages.success(request, f"Copy {copy.copy_code} added for '{copy.book.title}'.")
        return redirect("library:inventory_list")
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Add Book Copy",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Library", "library:index"),
                ("Book Copies", "library:inventory_list"),
                ("Add Book Copy", None),
            ],
            "cancel_url_name": "library:inventory_list",
        },
    )


class MemberListView(EBSMSListView):
    model = LibraryMember
    template_name = "core/list.html"
    search_fields = (
        "membership_number",
        "student__first_name",
        "student__last_name",
        "teacher__first_name",
        "teacher__last_name",
    )
    module_name = "Library Members"
    add_url_name = "library:member_add"
    extra_breadcrumbs = (("Library", "library:index"),)
    columns = (
        ("Membership No", "membership_number"),
        ("Name", "get_full_name"),
        ("Type", "get_member_type_display"),
        ("Expiry", "expiry_date"),
        ("Status", "is_active"),
    )
    row_urls = {"detail": "library:member_detail", "toggle": "library:member_toggle"}


def member_add(request):
    """Register a student or teacher as a library member."""
    form = LibraryMemberForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        member = register_member(
            member_type=form.cleaned_data["member_type"],
            student=form.cleaned_data.get("student"),
            teacher=form.cleaned_data.get("teacher"),
            user=request.user,
        )
        messages.success(request, f"Library membership registered for {member}.")
        return redirect("library:member_detail", pk=member.pk)
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Register Library Member",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Library", "library:index"),
                ("Library Members", "library:member_list"),
                ("Register Member", None),
            ],
            "cancel_url_name": "library:member_list",
        },
    )


class MemberDetailView(LoginRequiredMixin, DetailView):
    model = LibraryMember
    template_name = "library/member_detail.html"
    context_object_name = "member"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["issues"] = (
            self.object.issues.select_related("inventory_copy__book").order_by("-issued_on")[:15]
        )
        context["fines"] = LibraryFine.objects.filter(issue__member=self.object, is_paid=False).order_by("-created_at")
        context["page_title"] = f"{self.object.get_full_name}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Library", "library:index"),
            ("Library Members", "library:member_list"),
            (self.object.get_full_name, None),
        ]
        return context


class MemberToggleView(ToggleActiveView):
    model = LibraryMember
    module_name = "Library Member"
    list_url_name = "library:member_list"


def issue_add(request):
    """Issue an available book copy to a member."""
    form = BookIssueForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            issue = issue_book(
                copy=form.cleaned_data["copy"],
                member=form.cleaned_data["member"],
                due_days=form.cleaned_data["due_days"],
                user=request.user,
            )
            messages.success(request, f"Issued '{issue.inventory_copy.book.title}' to {issue.member}.")
            return redirect("library:issue_list")
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(
        request,
        "core/form.html",
        {
            "form": form,
            "page_title": "Issue Book",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Library", "library:index"),
                ("Issues", "library:issue_list"),
                ("Issue Book", None),
            ],
            "cancel_url_name": "library:issue_list",
        },
    )


class IssueListView(LoginRequiredMixin, ListView):
    model = BookIssue
    template_name = "library/issue_list.html"
    context_object_name = "issues"
    paginate_by = 20

    def get_queryset(self):
        qs = BookIssue.objects.select_related("inventory_copy__book", "member", "issued_by").all()
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(inventory_copy__copy_code__icontains=q)
                | Q(inventory_copy__book__title__icontains=q)
                | Q(member__membership_number__icontains=q)
                | Q(member__student__first_name__icontains=q)
                | Q(member__student__last_name__icontains=q)
                | Q(member__teacher__first_name__icontains=q)
                | Q(member__teacher__last_name__icontains=q)
            )
        status = self.request.GET.get("status", "").strip()
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        context["status_filter"] = self.request.GET.get("status", "").strip()
        context["page_title"] = "Book Issues"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Library", "library:index"), ("Issues", None)]
        return context


def issue_return(request, pk):
    """Return a book copy or mark it lost."""
    issue = get_object_or_404(
        BookIssue.objects.select_related("inventory_copy__book", "member"),
        pk=pk,
    )
    if request.method == "POST":
        mark_lost = request.POST.get("mark_lost") == "1"
        try:
            _, fine = return_book(issue=issue, user=request.user, mark_lost=mark_lost)
            if mark_lost:
                messages.warning(request, "Book copy marked as lost.")
            elif fine:
                messages.warning(request, f"Book returned with an overdue fine of GHS {fine.amount}.")
            else:
                messages.success(request, "Book copy returned successfully.")
            return redirect("library:issue_list")
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(
        request,
        "library/issue_return.html",
        {
            "issue": issue,
            "fine_amount": calculate_fine(issue)
            if issue.status in (BookIssue.Status.ISSUED, BookIssue.Status.OVERDUE)
            else 0,
            "page_title": "Return Book",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Library", "library:index"),
                ("Issues", "library:issue_list"),
                ("Return Book", None),
            ],
        },
    )


class FineListView(EBSMSListView):
    model = LibraryFine
    template_name = "core/list.html"
    search_fields = ("issue__inventory_copy__book__title", "issue__member__membership_number")
    module_name = "Library Fines"
    extra_breadcrumbs = (("Library", "library:index"),)
    columns = (
        ("Book", "issue"),
        ("Amount (GHS)", "amount"),
        ("Reason", "reason"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "library:fine_pay"}


def fine_pay(request, pk):
    """Mark a library fine as paid."""
    fine = get_object_or_404(LibraryFine, pk=pk)
    pay_fine(fine=fine, user=request.user)
    messages.success(request, f"Fine of GHS {fine.amount} marked as paid.")
    return redirect("library:fine_list")


def catalogue_export(request):
    """Export the book catalogue as CSV."""
    qs = Book.objects.select_related("category", "publisher").prefetch_related("authors").filter(is_active=True)
    rows = [
        [
            book.title,
            book.isbn,
            book.author_names,
            book.category.name if book.category else "",
            book.publisher.name if book.publisher else "",
            book.publication_year,
            book.language,
            book.shelf_location,
            book.total_copies,
            book.available_copies,
        ]
        for book in qs
    ]
    return export_csv_response(
        "library_catalogue.csv",
        ["Title", "ISBN", "Authors", "Category", "Publisher", "Year", "Language", "Shelf", "Total Copies", "Available"],
        rows,
    )


def issues_export(request):
    """Export book issues as CSV."""
    qs = BookIssue.objects.select_related("inventory_copy__book", "member", "issued_by").all()
    rows = [
        [
            issue.inventory_copy.book.title,
            issue.inventory_copy.copy_code,
            issue.member.membership_number,
            issue.member.get_full_name,
            issue.issued_on,
            issue.due_date,
            issue.returned_on,
            issue.get_status_display(),
            issue.issued_by.get_full_name() if issue.issued_by else "",
        ]
        for issue in qs
    ]
    return export_csv_response(
        "library_issues.csv",
        ["Book", "Copy", "Membership No", "Member", "Issued On", "Due Date", "Returned On", "Status", "Issued By"],
        rows,
    )
