"""Models for the students application: guardians, admissions, students."""

from django.db import models

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term
from core.models import BaseModel


class Guardian(BaseModel):
    """A parent or guardian responsible for one or more students."""

    class Gender(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"
        OTHER = "O", "Other"

    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    gender = models.CharField(max_length=1, choices=Gender.choices, blank=True, verbose_name="Gender")
    phone_number = models.CharField(max_length=20, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email")
    address = models.CharField(max_length=255, blank=True, verbose_name="Address")
    occupation = models.CharField(max_length=100, blank=True, verbose_name="Occupation")
    photo = models.ImageField(upload_to="guardians/", blank=True, null=True, verbose_name="Photo")

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Guardian"
        verbose_name_plural = "Guardians"

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class Student(BaseModel):
    """A registered student of the school."""

    class Gender(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"
        OTHER = "O", "Other"

    admission_number = models.CharField(max_length=20, unique=True, blank=True, verbose_name="Admission Number")
    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    other_names = models.CharField(max_length=100, blank=True, verbose_name="Other Names")
    gender = models.CharField(max_length=1, choices=Gender.choices, verbose_name="Gender")
    date_of_birth = models.DateField(verbose_name="Date of Birth")
    nationality = models.CharField(max_length=100, blank=True, verbose_name="Nationality")
    place_of_birth = models.CharField(max_length=100, blank=True, verbose_name="Place of Birth")
    religion = models.CharField(max_length=100, blank=True, verbose_name="Religion")
    address = models.CharField(max_length=255, blank=True, verbose_name="Home Address")
    phone_number = models.CharField(max_length=20, blank=True, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email")
    photo = models.ImageField(upload_to="students/", blank=True, null=True, verbose_name="Photo")
    medical_info = models.TextField(blank=True, verbose_name="Medical Information")
    emergency_contact_name = models.CharField(max_length=100, blank=True, verbose_name="Emergency Contact Name")
    emergency_contact_phone = models.CharField(max_length=20, blank=True, verbose_name="Emergency Contact Phone")
    enrolled_on = models.DateField(null=True, blank=True, verbose_name="Enrolled On")

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Student"
        verbose_name_plural = "Students"

    def __str__(self) -> str:
        return f"{self.get_full_name} ({self.admission_number})"

    @property
    def get_full_name(self) -> str:
        parts = [self.first_name, self.other_names, self.last_name]
        return " ".join(part for part in parts if part)

    def get_current_enrollment(self):
        return self.enrollments.filter(is_active=True, is_current=True).select_related("class_room", "academic_year").first()

    def current_class(self):
        enrollment = self.get_current_enrollment()
        return enrollment.class_room if enrollment else None

    def save(self, *args, **kwargs):
        self.first_name = self.first_name.title().strip() if self.first_name else self.first_name
        self.last_name = self.last_name.title().strip() if self.last_name else self.last_name
        self.other_names = self.other_names.title().strip() if self.other_names else self.other_names
        if not self.admission_number:
            from .services import generate_admission_number

            self.admission_number = generate_admission_number()
        super().save(*args, **kwargs)


class StudentGuardian(BaseModel):
    """Through model linking a student to multiple guardians."""

    class Relationship(models.TextChoices):
        FATHER = "FATHER", "Father"
        MOTHER = "MOTHER", "Mother"
        GUARDIAN = "GUARDIAN", "Guardian"
        OTHER = "OTHER", "Other"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="guardians_links", verbose_name="Student")
    guardian = models.ForeignKey(Guardian, on_delete=models.CASCADE, related_name="students_links", verbose_name="Guardian")
    relationship = models.CharField(max_length=10, choices=Relationship.choices, default=Relationship.GUARDIAN, verbose_name="Relationship")
    is_primary = models.BooleanField(default=False, verbose_name="Primary Contact")

    class Meta:
        unique_together = ("student", "guardian")
        verbose_name = "Student Guardian"
        verbose_name_plural = "Student Guardians"

    def __str__(self) -> str:
        return f"{self.guardian} - {self.student}"


class AdmissionApplication(BaseModel):
    """A pending or processed admission application."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        COMPLETED = "COMPLETED", "Completed"

    class Gender(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"
        OTHER = "O", "Other"

    applicant_number = models.CharField(max_length=20, unique=True, blank=True, verbose_name="Applicant Number")
    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    gender = models.CharField(max_length=1, choices=Gender.choices, verbose_name="Gender")
    date_of_birth = models.DateField(verbose_name="Date of Birth")
    phone_number = models.CharField(max_length=20, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email")
    address = models.CharField(max_length=255, blank=True, verbose_name="Address")
    previous_school = models.CharField(max_length=150, blank=True, verbose_name="Previous School")
    requested_level = models.ForeignKey(SchoolLevel, on_delete=models.SET_NULL, null=True, blank=True, related_name="admissions", verbose_name="Requested Level")
    requested_class = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True, blank=True, related_name="admissions", verbose_name="Requested Class")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, verbose_name="Status")
    guardian_name = models.CharField(max_length=150, blank=True, verbose_name="Guardian Name")
    guardian_phone = models.CharField(max_length=20, blank=True, verbose_name="Guardian Phone")
    applied_on = models.DateField(auto_now_add=True, verbose_name="Applied On")

    class Meta:
        ordering = ["-applied_on"]
        verbose_name = "Admission Application"
        verbose_name_plural = "Admission Applications"

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name} ({self.status})"

    @property
    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def save(self, *args, **kwargs):
        if not self.applicant_number:
            from .services import generate_applicant_number

            self.applicant_number = generate_applicant_number()
        super().save(*args, **kwargs)


class StudentEnrollment(BaseModel):
    """A student's class enrollment record for an academic year (history preserved)."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments", verbose_name="Student")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="enrollments", verbose_name="Academic Year")
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="enrollments", verbose_name="Class")
    term = models.ForeignKey(
        Term,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enrollments",
        verbose_name="Term",
    )
    enrollment_date = models.DateField(auto_now_add=True, verbose_name="Enrollment Date")
    is_current = models.BooleanField(default=True, verbose_name="Current Enrollment")

    class Meta:
        ordering = ["-enrollment_date"]
        unique_together = ("student", "academic_year")
        verbose_name = "Student Enrollment"
        verbose_name_plural = "Student Enrollments"

    def __str__(self) -> str:
        return f"{self.student} - {self.class_room} ({self.academic_year})"


class StudentDocument(BaseModel):
    """A secure uploaded document attached to a student's record."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="documents", verbose_name="Student")
    title = models.CharField(max_length=150, verbose_name="Title")
    document = models.FileField(upload_to="students/documents/", verbose_name="Document")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")
    uploaded_by = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_student_documents",
        verbose_name="Uploaded By",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Student Document"
        verbose_name_plural = "Student Documents"

    def __str__(self) -> str:
        return f"{self.title} - {self.student}"


class StudentSubject(BaseModel):
    """A subject offered by a student for a specific academic year."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="subjects_offered", verbose_name="Student")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="students_offering", verbose_name="Subject")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="student_subjects", verbose_name="Academic Year")

    class Meta:
        ordering = ["academic_year", "subject__name"]
        unique_together = ("student", "subject", "academic_year")
        verbose_name = "Student Subject"
        verbose_name_plural = "Student Subjects"

    def __str__(self) -> str:
        return f"{self.student} - {self.subject} ({self.academic_year})"
