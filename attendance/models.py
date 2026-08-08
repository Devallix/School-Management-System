"""Models for the attendance application."""

from django.db import models

from academics.models import AcademicYear, ClassRoom, Term
from core.models import BaseModel


class AttendanceRecord(BaseModel):
    """A single day's attendance status for a student."""

    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"
        EXCUSED = "EXCUSED", "Excused"

    student = models.ForeignKey(
        "students.Student", on_delete=models.CASCADE, related_name="attendance_records", verbose_name="Student"
    )
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="attendance_records", verbose_name="Class")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="attendance_records", verbose_name="Academic Year")
    term = models.ForeignKey(Term, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_records", verbose_name="Term")
    date = models.DateField(verbose_name="Date")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT, verbose_name="Status")
    check_in_time = models.TimeField(null=True, blank=True, verbose_name="Check-In Time")
    remarks = models.CharField(max_length=255, blank=True, verbose_name="Remarks")
    recorded_by = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_attendance",
        verbose_name="Recorded By",
    )

    class Meta:
        ordering = ["-date", "student__last_name", "student__first_name"]
        unique_together = ("student", "date")
        indexes = [models.Index(fields=["class_room", "date"])]
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"

    def __str__(self) -> str:
        return f"{self.student} - {self.status} on {self.date:%d %b %Y}"
