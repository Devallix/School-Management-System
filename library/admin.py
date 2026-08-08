"""Admin registrations for the library application."""

from django.contrib import admin

from .models import Author, Book, BookCategory, BookInventory, BookIssue, LibraryFine, LibraryMember, Publisher


@admin.register(BookCategory)
class BookCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "is_active")
    search_fields = ("name",)


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("get_full_name", "nationality", "is_active")
    search_fields = ("first_name", "last_name")


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "phone_number", "email", "is_active")
    search_fields = ("name",)


class BookInventoryInline(admin.TabularInline):
    model = BookInventory
    extra = 0


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "isbn", "category", "publisher", "total_copies", "available_copies", "is_active")
    list_filter = ("category", "publisher", "publication_year")
    search_fields = ("title", "isbn")
    inlines = (BookInventoryInline,)


@admin.register(BookInventory)
class BookInventoryAdmin(admin.ModelAdmin):
    list_display = ("copy_code", "book", "status", "acquisition_date", "condition", "is_active")
    list_filter = ("status",)
    search_fields = ("copy_code", "book__title")


@admin.register(LibraryMember)
class LibraryMemberAdmin(admin.ModelAdmin):
    list_display = ("membership_number", "member_type", "student", "teacher", "joined_on", "expiry_date", "is_active")
    list_filter = ("member_type",)
    search_fields = ("membership_number", "student__first_name", "student__last_name")


@admin.register(BookIssue)
class BookIssueAdmin(admin.ModelAdmin):
    list_display = ("inventory_copy", "member", "issued_on", "due_date", "returned_on", "status", "issued_by")
    list_filter = ("status",)
    search_fields = ("inventory_copy__copy_code", "inventory_copy__book__title")


@admin.register(LibraryFine)
class LibraryFineAdmin(admin.ModelAdmin):
    list_display = ("issue", "amount", "reason", "is_paid", "paid_on")
    list_filter = ("is_paid",)
    search_fields = ("issue__inventory_copy__book__title",)
