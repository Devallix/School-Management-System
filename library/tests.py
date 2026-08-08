"""Tests for the library application."""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from students.models import Student
from teachers.models import Teacher

from .models import Book, BookInventory, BookIssue, LibraryMember
from .services import (
    add_book_copy,
    calculate_fine,
    issue_book,
    library_summary,
    pay_fine,
    register_member,
    return_book,
)

User = get_user_model()


class LibraryServicesTests(TestCase):
    """Verify membership, issue, return, and fine workflows."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.student = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        cls.teacher = Teacher.objects.create(employee_number="TCH-2025-0001", first_name="Kofi", last_name="Annor")
        cls.book = Book.objects.create(title="Mathematics for Primary Schools", isbn="978-0001")
        cls.category = cls.book.category

    def test_register_student_member(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        self.assertRegex(member.membership_number, r"^LBM-\d{4}-\d{4}$")
        self.assertEqual(member.student, self.student)
        self.assertIsNone(member.teacher)

    def test_register_member_reuses_existing(self) -> None:
        first = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        second = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(LibraryMember.objects.count(), 1)

    def test_register_member_requires_student(self) -> None:
        with self.assertRaises(ValueError):
            register_member(member_type=LibraryMember.MemberType.STUDENT, user=self.user)

    def test_add_copy_updates_counts(self) -> None:
        copy = add_book_copy(book=self.book, user=self.user)
        self.book.refresh_from_db()
        self.assertEqual(self.book.total_copies, 1)
        self.assertEqual(self.book.available_copies, 1)
        self.assertEqual(copy.status, BookInventory.Status.AVAILABLE)

    def test_issue_and_return(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue = issue_book(copy=copy, member=member, user=self.user)
        self.assertEqual(issue.status, BookIssue.Status.ISSUED)
        copy.refresh_from_db()
        self.assertEqual(copy.status, BookInventory.Status.ISSUED)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 0)

        returned, fine = return_book(issue=issue, user=self.user)
        self.assertEqual(returned.status, BookIssue.Status.RETURNED)
        self.assertIsNone(fine)
        copy.refresh_from_db()
        self.assertEqual(copy.status, BookInventory.Status.AVAILABLE)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 1)

    def test_issue_requires_available_copy(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue_book(copy=copy, member=member, user=self.user)
        with self.assertRaises(ValueError):
            issue_book(copy=copy, member=member, user=self.user)

    def test_return_book_twice_rejected(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue = issue_book(copy=copy, member=member, user=self.user)
        return_book(issue=issue, user=self.user)
        with self.assertRaises(ValueError):
            return_book(issue=issue, user=self.user)

    def test_mark_lost_does_not_restock(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue = issue_book(copy=copy, member=member, user=self.user)
        returned, _ = return_book(issue=issue, user=self.user, mark_lost=True)
        self.assertEqual(returned.status, BookIssue.Status.LOST)
        copy.refresh_from_db()
        self.assertEqual(copy.status, BookInventory.Status.LOST)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 0)

    def test_calculate_fine_grace_and_cap(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue = issue_book(copy=copy, member=member, due_days=14, user=self.user)
        issue.due_date = date.today() - timedelta(days=1)
        self.assertEqual(calculate_fine(issue), 0.0)  # within grace
        issue.due_date = date.today() - timedelta(days=3)
        self.assertEqual(calculate_fine(issue), 1.0)  # 2 charged days x 0.50
        issue.due_date = date.today() - timedelta(days=100)
        self.assertEqual(calculate_fine(issue), 30.0)  # capped at 60 days

    def test_overdue_return_creates_fine(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue = issue_book(copy=copy, member=member, due_days=14, user=self.user)
        issue.due_date = date.today() - timedelta(days=5)
        issue.save(update_fields=["due_date"])
        _, fine = return_book(issue=issue, user=self.user)
        self.assertIsNotNone(fine)
        self.assertEqual(float(fine.amount), 2.0)
        self.assertFalse(fine.is_paid)

    def test_pay_fine(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=self.student, user=self.user)
        copy = add_book_copy(book=self.book, user=self.user)
        issue = issue_book(copy=copy, member=member, due_days=14, user=self.user)
        issue.due_date = date.today() - timedelta(days=5)
        issue.save(update_fields=["due_date"])
        _, fine = return_book(issue=issue, user=self.user)
        pay_fine(fine=fine, user=self.user)
        fine.refresh_from_db()
        self.assertTrue(fine.is_paid)

    def test_library_summary(self) -> None:
        member = register_member(member_type=LibraryMember.MemberType.TEACHER, teacher=self.teacher, user=self.user)
        add_book_copy(book=self.book, user=self.user)
        copy = self.book.inventory.first()
        issue_book(copy=copy, member=member, user=self.user)
        summary = library_summary()
        self.assertEqual(summary["total_books"], 1)
        self.assertEqual(summary["available"], 0)
        self.assertEqual(summary["issued"], 1)
        self.assertEqual(summary["members"], 1)


class LibraryViewTests(TestCase):
    """Verify library pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.student = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        cls.book = Book.objects.create(title="Mathematics for Primary Schools", isbn="978-0001")
        add_book_copy(book=cls.book, user=cls.user)
        cls.member = register_member(member_type=LibraryMember.MemberType.STUDENT, student=cls.student, user=cls.user)

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_index(self) -> None:
        response = self.client.get(reverse("library:index"))
        self.assertEqual(response.status_code, 200)

    def test_catalogue(self) -> None:
        response = self.client.get(reverse("library:catalogue"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mathematics for Primary Schools")

    def test_catalogue_search(self) -> None:
        response = self.client.get(reverse("library:catalogue"), {"q": "Mathematics"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mathematics")

    def test_book_detail(self) -> None:
        response = self.client.get(reverse("library:book_detail", args=[self.book.pk]))
        self.assertEqual(response.status_code, 200)

    def test_book_add(self) -> None:
        response = self.client.post(
            reverse("library:book_add"),
            {"title": "Science Textbook", "isbn": "978-0002", "publication_year": "2024", "language": "English", "description": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Book.objects.filter(title="Science Textbook").exists())

    def test_inventory_add(self) -> None:
        response = self.client.post(reverse("library:inventory_add"), {"book": self.book.pk, "acquisition_date": "2025-09-01", "condition": "New"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.book.inventory.count(), 2)

    def test_member_list(self) -> None:
        response = self.client.get(reverse("library:member_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_member_detail(self) -> None:
        response = self.client.get(reverse("library:member_detail", args=[self.member.pk]))
        self.assertEqual(response.status_code, 200)

    def test_member_add_student(self) -> None:
        other = Student.objects.create(admission_number="EBS-2025-0002", first_name="Yaw", last_name="Mensah", gender="M", date_of_birth="2012-01-01")
        response = self.client.post(reverse("library:member_add"), {"member_type": "STUDENT", "student": other.pk, "teacher": ""})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(LibraryMember.objects.filter(student=other).exists())

    def test_issue_flow(self) -> None:
        copy = self.book.inventory.first()
        response = self.client.post(
            reverse("library:issue_add"),
            {"member": self.member.pk, "copy": copy.pk, "due_days": "14"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(BookIssue.objects.filter(member=self.member).exists())

    def test_issue_list(self) -> None:
        response = self.client.get(reverse("library:issue_list"))
        self.assertEqual(response.status_code, 200)

    def test_issue_return(self) -> None:
        copy = self.book.inventory.first()
        issue = issue_book(copy=copy, member=self.member, user=self.user)
        response = self.client.post(reverse("library:issue_return", args=[issue.pk]))
        self.assertEqual(response.status_code, 302)
        issue.refresh_from_db()
        self.assertEqual(issue.status, BookIssue.Status.RETURNED)

    def test_fine_list_and_pay(self) -> None:
        copy = self.book.inventory.first()
        issue = issue_book(copy=copy, member=self.member, user=self.user)
        issue.due_date = date.today() - timedelta(days=5)
        issue.save(update_fields=["due_date"])
        _, fine = return_book(issue=issue, user=self.user)
        self.assertIsNotNone(fine)
        response = self.client.get(reverse("library:fine_list"))
        self.assertEqual(response.status_code, 200)
        pay_response = self.client.get(reverse("library:fine_pay", args=[fine.pk]))
        self.assertEqual(pay_response.status_code, 302)
        fine.refresh_from_db()
        self.assertTrue(fine.is_paid)

    def test_catalogue_export(self) -> None:
        response = self.client.get(reverse("library:catalogue_export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])

    def test_issues_export(self) -> None:
        response = self.client.get(reverse("library:issues_export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
