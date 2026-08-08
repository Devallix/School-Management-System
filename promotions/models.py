"""Models for the promotions application."""

from django.conf import settings
from django.db import models

from academics.models import AcademicYear, ClassRoom
from core.models import BaseModel


class PromotionBatch(BaseModel):
    """A single promotion exercise moving a class to the next academic year."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"

    name = models.CharField(max_length=150, verbose_name="Batch Name")
    from_academic_year = models.ForeignKey(
        AcademicYear, on_delete=models.CASCADE, related_name="promotion_batches_from", verbose_name="From Academic Year"
    )
    to_academic_year = models.ForeignKey(
        AcademicYear, on_delete=models.CASCADE, related_name="promotion_batches_to", verbose_name="To Academic Year"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, verbose_name="Status")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="promotion_batches",
        verbose_name="Created By",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Promotion Batch"
        verbose_name_plural = "Promotion Batches"

    def __str__(self) -> str:
        return f"{self.name} ({self.from_academic_year} -> {self.to_academic_year})"


class PromotionRecord(BaseModel):
    """The promotion outcome for a single student within a batch."""

    class Status(models.TextChoices):
        PROMOTED = "PROMOTED", "Promoted"
        REPEATED = "REPEATED", "Repeated"
        GRADUATED = "GRADUATED", "Graduated"

    batch = models.ForeignKey(PromotionBatch, on_delete=models.CASCADE, related_name="records", verbose_name="Batch")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="promotion_records", verbose_name="Student")
    from_class = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="promotion_records_from", verbose_name="From Class")
    to_class = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True, blank=True, related_name="promotion_records_to", verbose_name="To Class")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PROMOTED, verbose_name="Status")
    average_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name="Average Score")

    class Meta:
        ordering = ["student__last_name", "student__first_name"]
        unique_together = ("batch", "student")
        verbose_name = "Promotion Record"
        verbose_name_plural = "Promotion Records"

    def __str__(self) -> str:
        return f"{self.student} - {self.get_status_display()}"
