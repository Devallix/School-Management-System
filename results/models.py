"""Models for the results (examinations) application."""

from django.db import models

from academics.models import AcademicYear, ClassRoom, Subject, Term
from core.models import BaseModel


class Examination(BaseModel):
    """An examination session within a term, e.g. End of Term 1 Examination."""

    class Type(models.TextChoices):
        EXAMINATION = "EXAM", "Examination"
        TEST = "TEST", "Test"
        ASSESSMENT = "ASSESS", "Assessment"

    name = models.CharField(max_length=150, verbose_name="Examination Name")
    exam_type = models.CharField(max_length=10, choices=Type.choices, default=Type.EXAMINATION, verbose_name="Type")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="examinations", verbose_name="Academic Year")
    term = models.ForeignKey(Term, on_delete=models.CASCADE, related_name="examinations", verbose_name="Term")
    start_date = models.DateField(verbose_name="Start Date")
    end_date = models.DateField(verbose_name="End Date")

    class Meta:
        ordering = ["-start_date"]
        unique_together = ("name", "term")
        verbose_name = "Examination"
        verbose_name_plural = "Examinations"

    def __str__(self) -> str:
        return f"{self.name} ({self.term})"


class StudentResult(BaseModel):
    """A student's scored result in a subject for an examination."""

    student = models.ForeignKey(
        "students.Student", on_delete=models.CASCADE, related_name="results", verbose_name="Student"
    )
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="results", verbose_name="Examination")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="results", verbose_name="Subject")
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="results", verbose_name="Class")
    class_score = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Class Score (0-40)")
    exam_score = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Exam Score (0-60)")
    total_score = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Total Score")
    grade = models.CharField(max_length=2, blank=True, verbose_name="Grade")
    remark = models.CharField(max_length=100, blank=True, verbose_name="Remark")
    recorded_by = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_results",
        verbose_name="Recorded By",
    )

    class Meta:
        ordering = ["subject__name"]
        unique_together = ("student", "examination", "subject")
        indexes = [models.Index(fields=["class_room", "examination"])]
        verbose_name = "Student Result"
        verbose_name_plural = "Student Results"

    def __str__(self) -> str:
        return f"{self.student} - {self.subject} ({self.total_score})"
