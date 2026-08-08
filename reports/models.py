from django.db import models

from academics.models import AcademicYear, ClassRoom
from students.models import Student


class StudentReportRemark(models.Model):
    """Persists teacher and headmaster remarks for a student's cumulative report."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="report_remarks", verbose_name="Student")
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="report_remarks", verbose_name="Class")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="report_remarks", verbose_name="Academic Year")
    teacher_remark = models.TextField(blank=True, verbose_name="Class Teacher Remark")
    headmaster_remark = models.TextField(blank=True, verbose_name="Head Teacher Remark")

    class Meta:
        unique_together = ("student", "class_room", "academic_year")
        verbose_name = "Student Report Remark"
        verbose_name_plural = "Student Report Remarks"

    def __str__(self) -> str:
        return f"Remarks for {self.student} - {self.class_room} ({self.academic_year})"
