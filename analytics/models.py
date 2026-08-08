"""Models for the analytics application."""

from datetime import date

from django.db import models

from core.models import BaseModel


class StudentRiskFlag(BaseModel):
    """A persisted rule-based risk assessment for a student in an academic year."""

    class Level(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="risk_flags",
        verbose_name="Student",
    )
    academic_year = models.ForeignKey(
        "academics.AcademicYear",
        on_delete=models.CASCADE,
        related_name="risk_flags",
        verbose_name="Academic Year",
    )
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.LOW, verbose_name="Risk Level")
    attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Attendance Rate (%)")
    average_score = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Average Score")
    flags = models.CharField(max_length=255, blank=True, verbose_name="Risk Flags")
    recommendations = models.TextField(blank=True, verbose_name="Recommendations")
    assessed_on = models.DateField(default=date.today, verbose_name="Assessed On")

    class Meta:
        ordering = ["-level", "student__last_name", "student__first_name"]
        unique_together = ("student", "academic_year")
        verbose_name = "Student Risk Flag"
        verbose_name_plural = "Student Risk Flags"

    def __str__(self) -> str:
        return f"{self.student} - {self.level} ({self.academic_year})"
