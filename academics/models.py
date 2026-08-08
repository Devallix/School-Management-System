"""Models for the academics application."""

from django.db import models

from core.models import BaseModel


class AcademicYear(BaseModel):
    """A school year such as 2025/2026."""

    name = models.CharField(max_length=9, unique=True, verbose_name="Academic Year")
    start_date = models.DateField(verbose_name="Start Date")
    end_date = models.DateField(verbose_name="End Date")
    is_current = models.BooleanField(default=False, verbose_name="Current Year")

    class Meta:
        ordering = ["-name"]
        verbose_name = "Academic Year"
        verbose_name_plural = "Academic Years"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if self.is_current:
            type(self).objects.filter(is_current=True).update(is_current=False)
        super().save(*args, **kwargs)


class Term(BaseModel):
    """A term within an academic year."""

    academic_year = models.ForeignKey(
        AcademicYear, on_delete=models.CASCADE, related_name="terms", verbose_name="Academic Year"
    )
    name = models.CharField(max_length=50, verbose_name="Term Name")
    start_date = models.DateField(verbose_name="Start Date")
    end_date = models.DateField(verbose_name="End Date")
    is_current = models.BooleanField(default=False, verbose_name="Current Term")

    class Meta:
        ordering = ["academic_year", "start_date"]
        unique_together = ("academic_year", "name")
        verbose_name = "Term"
        verbose_name_plural = "Terms"

    def __str__(self) -> str:
        return f"{self.academic_year} - {self.name}"

    def save(self, *args, **kwargs):
        if self.is_current:
            type(self).objects.filter(academic_year=self.academic_year).update(is_current=False)
        super().save(*args, **kwargs)


class SchoolLevel(BaseModel):
    """An education level such as KG, Primary, Junior High School."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Level Name")
    code = models.CharField(max_length=10, unique=True, verbose_name="Code")
    next_level = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="previous_levels",
        verbose_name="Next Level",
    )

    class Meta:
        ordering = ["code"]
        verbose_name = "School Level"
        verbose_name_plural = "School Levels"

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Subject(BaseModel):
    """A subject taught in the school."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Subject Name")
    code = models.CharField(max_length=10, unique=True, verbose_name="Code")
    is_core = models.BooleanField(default=False, verbose_name="Core Subject")

    class Meta:
        ordering = ["name"]
        verbose_name = "Subject"
        verbose_name_plural = "Subjects"

    def __str__(self) -> str:
        return self.name


class ClassRoom(BaseModel):
    """A class within a school level, e.g. Primary 4."""

    level = models.ForeignKey(
        SchoolLevel, on_delete=models.CASCADE, related_name="classes", verbose_name="Level"
    )
    name = models.CharField(max_length=100, verbose_name="Class Name")
    code = models.CharField(max_length=10, unique=True, verbose_name="Code")
    subjects = models.ManyToManyField(
        "Subject",
        related_name="classrooms",
        blank=True,
        verbose_name="Assigned Subjects",
    )

    class Meta:
        ordering = ["level", "name"]
        unique_together = ("level", "name")
        verbose_name = "Class"
        verbose_name_plural = "Classes"

    def __str__(self) -> str:
        return self.name

    @property
    def subject_names(self) -> str:
        return ", ".join(self.subjects.values_list("name", flat=True))
