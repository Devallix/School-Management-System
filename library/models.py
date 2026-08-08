"""Models for the library application."""

from datetime import date

from django.conf import settings
from django.db import models

from core.models import BaseModel


class BookCategory(BaseModel):
    """A category used to organise the book catalogue."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Category Name")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")

    class Meta:
        ordering = ["name"]
        verbose_name = "Book Category"
        verbose_name_plural = "Book Categories"

    def __str__(self) -> str:
        return self.name


class Author(BaseModel):
    """An author of one or more catalogue books."""

    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    nationality = models.CharField(max_length=100, blank=True, verbose_name="Nationality")
    biography = models.TextField(blank=True, verbose_name="Biography")

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Author"
        verbose_name_plural = "Authors"

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class Publisher(BaseModel):
    """A publisher of catalogue books."""

    name = models.CharField(max_length=150, unique=True, verbose_name="Publisher Name")
    address = models.CharField(max_length=255, blank=True, verbose_name="Address")
    phone_number = models.CharField(max_length=20, blank=True, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email")

    class Meta:
        ordering = ["name"]
        verbose_name = "Publisher"
        verbose_name_plural = "Publishers"

    def __str__(self) -> str:
        return self.name


class Book(BaseModel):
    """A title in the library catalogue."""

    title = models.CharField(max_length=200, verbose_name="Title")
    isbn = models.CharField(max_length=20, unique=True, blank=True, verbose_name="ISBN")
    category = models.ForeignKey(
        BookCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="books",
        verbose_name="Category",
    )
    authors = models.ManyToManyField(Author, blank=True, related_name="books", verbose_name="Authors")
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="books",
        verbose_name="Publisher",
    )
    publication_year = models.PositiveIntegerField(null=True, blank=True, verbose_name="Publication Year")
    language = models.CharField(max_length=50, blank=True, verbose_name="Language")
    shelf_location = models.CharField(max_length=50, blank=True, verbose_name="Shelf Location")
    cover = models.ImageField(upload_to="library/covers/", blank=True, null=True, verbose_name="Cover Image")
    description = models.TextField(blank=True, verbose_name="Description")
    total_copies = models.PositiveIntegerField(default=0, verbose_name="Total Copies")
    available_copies = models.PositiveIntegerField(default=0, verbose_name="Available Copies")

    class Meta:
        ordering = ["title"]
        verbose_name = "Book"
        verbose_name_plural = "Books"

    def __str__(self) -> str:
        return self.title

    @property
    def author_names(self) -> str:
        return ", ".join(author.get_full_name for author in self.authors.all())

    @property
    def issued_copies(self) -> int:
        return self.total_copies - self.available_copies


class BookInventory(BaseModel):
    """A physical copy of a book tracked through the library."""

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        ISSUED = "ISSUED", "Issued"
        LOST = "LOST", "Lost"
        DAMAGED = "DAMAGED", "Damaged"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="inventory", verbose_name="Book")
    copy_code = models.CharField(max_length=30, unique=True, verbose_name="Copy Code / Barcode")
    acquisition_date = models.DateField(default=date.today, verbose_name="Acquisition Date")
    condition = models.CharField(max_length=50, blank=True, verbose_name="Condition")
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.AVAILABLE,
        verbose_name="Status",
    )

    class Meta:
        ordering = ["copy_code"]
        verbose_name = "Book Copy"
        verbose_name_plural = "Book Copies"

    def __str__(self) -> str:
        return f"{self.book.title} - {self.copy_code}"


class LibraryMember(BaseModel):
    """A registered library member (student or teacher)."""

    class MemberType(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        TEACHER = "TEACHER", "Teacher"

    membership_number = models.CharField(max_length=20, unique=True, verbose_name="Membership Number")
    member_type = models.CharField(max_length=10, choices=MemberType.choices, verbose_name="Member Type")
    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="library_memberships",
        verbose_name="Student",
    )
    teacher = models.ForeignKey(
        "teachers.Teacher",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="library_memberships",
        verbose_name="Teacher",
    )
    joined_on = models.DateField(default=date.today, verbose_name="Joined On")
    expiry_date = models.DateField(null=True, blank=True, verbose_name="Membership Expiry")

    class Meta:
        ordering = ["-joined_on"]
        verbose_name = "Library Member"
        verbose_name_plural = "Library Members"

    def __str__(self) -> str:
        return f"{self.get_full_name} ({self.membership_number})"

    @property
    def get_full_name(self) -> str:
        if self.student:
            return self.student.get_full_name
        if self.teacher:
            return self.teacher.get_full_name
        return self.membership_number


class BookIssue(BaseModel):
    """A library book issued to a member."""

    class Status(models.TextChoices):
        ISSUED = "ISSUED", "Issued"
        RETURNED = "RETURNED", "Returned"
        OVERDUE = "OVERDUE", "Overdue"
        LOST = "LOST", "Lost"

    inventory_copy = models.ForeignKey(
        BookInventory,
        on_delete=models.CASCADE,
        related_name="issues",
        verbose_name="Book Copy",
    )
    member = models.ForeignKey(LibraryMember, on_delete=models.CASCADE, related_name="issues", verbose_name="Member")
    issued_on = models.DateField(default=date.today, verbose_name="Issued On")
    due_date = models.DateField(verbose_name="Due Date")
    returned_on = models.DateField(null=True, blank=True, verbose_name="Returned On")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ISSUED, verbose_name="Status")
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issued_books",
        verbose_name="Issued By",
    )
    returned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="returned_books",
        verbose_name="Returned By",
    )

    class Meta:
        ordering = ["-issued_on"]
        verbose_name = "Book Issue"
        verbose_name_plural = "Book Issues"

    def __str__(self) -> str:
        return f"{self.inventory_copy.book.title} -> {self.member}"

    @property
    def days_overdue(self) -> int:
        if self.returned_on:
            end = self.returned_on
        else:
            end = date.today()
        return max(0, (end - self.due_date).days)


class LibraryFine(BaseModel):
    """A fine applied for an overdue or lost library book."""

    issue = models.ForeignKey(BookIssue, on_delete=models.CASCADE, related_name="fines", verbose_name="Book Issue")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Amount (GHS)")
    reason = models.CharField(max_length=200, blank=True, verbose_name="Reason")
    is_paid = models.BooleanField(default=False, verbose_name="Paid")
    paid_on = models.DateField(null=True, blank=True, verbose_name="Paid On")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Library Fine"
        verbose_name_plural = "Library Fines"

    def __str__(self) -> str:
        return f"Fine GHS {self.amount} - {self.issue}"
