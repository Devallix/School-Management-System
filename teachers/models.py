"""Models for the teachers application."""

from django.conf import settings
from django.db import models

from academics.models import AcademicYear, ClassRoom, Subject
from core.models import BaseModel


class Teacher(BaseModel):
    """A staff member who teaches at the school."""

    class Gender(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"
        OTHER = "O", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_profile",
        verbose_name="User Account",
    )
    employee_number = models.CharField(max_length=20, unique=True, blank=True, verbose_name="Employee Number")
    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    other_names = models.CharField(max_length=100, blank=True, verbose_name="Other Names")
    gender = models.CharField(max_length=1, choices=Gender.choices, blank=True, verbose_name="Gender")
    date_of_birth = models.DateField(null=True, blank=True, verbose_name="Date of Birth")
    nationality = models.CharField(max_length=100, blank=True, verbose_name="Nationality")
    religion = models.CharField(max_length=100, blank=True, verbose_name="Religion")
    qualification = models.CharField(max_length=150, blank=True, verbose_name="Qualification")
    specialization = models.CharField(max_length=150, blank=True, verbose_name="Area of Specialization")
    date_of_employment = models.DateField(null=True, blank=True, verbose_name="Date of Employment")
    phone_number = models.CharField(max_length=20, blank=True, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email")
    address = models.CharField(max_length=255, blank=True, verbose_name="Address")
    photo = models.ImageField(upload_to="teachers/", blank=True, null=True, verbose_name="Photo")
    is_form_teacher = models.BooleanField(default=False, verbose_name="Form Teacher")

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Teacher"
        verbose_name_plural = "Teachers"

    def __str__(self) -> str:
        return f"{self.get_full_name} ({self.employee_number})"

    def save(self, *args, **kwargs):
        if not self.employee_number:
            from .services import generate_employee_number

            self.employee_number = generate_employee_number()
        super().save(*args, **kwargs)

    @property
    def get_full_name(self) -> str:
        parts = [self.first_name, self.other_names, self.last_name]
        return " ".join(part for part in parts if part)

    def current_classes(self):
        from academics.services import get_current_academic_year

        year = get_current_academic_year()
        qs = self.class_assignments.all()
        if year:
            qs = qs.filter(academic_year=year)
        return [a.class_room for a in qs.select_related("class_room")]


class TeacherClassAssignment(BaseModel):
    """Assigns a teacher to a class for an academic year (one per class/year)."""

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="class_assignments", verbose_name="Teacher")
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="teacher_assignments", verbose_name="Class")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="class_assignments", verbose_name="Academic Year")
    is_form_teacher = models.BooleanField(default=False, verbose_name="Form Teacher")

    class Meta:
        ordering = ["academic_year", "class_room"]
        unique_together = ("teacher", "class_room", "academic_year")
        verbose_name = "Class Assignment"
        verbose_name_plural = "Class Assignments"

    def __str__(self) -> str:
        return f"{self.teacher} -> {self.class_room} ({self.academic_year})"


class TeacherSubjectAssignment(BaseModel):
    """Assigns a teacher to teach a subject in an academic year."""

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="subject_assignments", verbose_name="Teacher")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_assignments", verbose_name="Subject")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="subject_assignments", verbose_name="Academic Year")

    class Meta:
        ordering = ["academic_year", "subject"]
        unique_together = ("teacher", "subject", "academic_year")
        verbose_name = "Subject Assignment"
        verbose_name_plural = "Subject Assignments"

    def __str__(self) -> str:
        return f"{self.teacher} -> {self.subject} ({self.academic_year})"


class TeacherDocument(BaseModel):
    """A secure uploaded document attached to a teacher's record."""

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="documents", verbose_name="Teacher")
    title = models.CharField(max_length=150, verbose_name="Title")
    document = models.FileField(upload_to="teachers/documents/", verbose_name="Document")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_teacher_documents",
        verbose_name="Uploaded By",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Teacher Document"
        verbose_name_plural = "Teacher Documents"

    def __str__(self) -> str:
        return f"{self.title} - {self.teacher}"


class DutyType(BaseModel):
    """A recurring duty a teacher may be assigned (e.g. Morning Assembly)."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Duty Name")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")

    class Meta:
        ordering = ["name"]
        verbose_name = "Duty Type"
        verbose_name_plural = "Duty Types"

    def __str__(self) -> str:
        return self.name


class DutyAssignment(BaseModel):
    """Assigns a duty type to a teacher on a specific day of the week."""

    class Day(models.TextChoices):
        MONDAY = "MON", "Monday"
        TUESDAY = "TUE", "Tuesday"
        WEDNESDAY = "WED", "Wednesday"
        THURSDAY = "THU", "Thursday"
        FRIDAY = "FRI", "Friday"
        SATURDAY = "SAT", "Saturday"
        SUNDAY = "SUN", "Sunday"

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="duty_assignments", verbose_name="Teacher")
    day = models.CharField(max_length=3, choices=Day.choices, verbose_name="Day")
    duty_type = models.ForeignKey(DutyType, on_delete=models.CASCADE, related_name="assignments", verbose_name="Duty")

    class Meta:
        ordering = ["teacher__last_name", "teacher__first_name", "day", "duty_type__name"]
        unique_together = ("teacher", "day", "duty_type")
        verbose_name = "Duty Assignment"
        verbose_name_plural = "Duty Assignments"

    def __str__(self) -> str:
        return f"{self.teacher.get_full_name} - {self.get_day_display()} - {self.duty_type.name}"
