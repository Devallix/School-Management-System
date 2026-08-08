"""Models for system settings, security, backup and preferences."""

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import models

from academics.models import AcademicYear, Term
from core.models import BaseModel


class SchoolProfile(BaseModel):
    """Singleton holding the school's branding and contact details."""

    school_name = models.CharField(max_length=150, default="Ebenezer Educational Centre", verbose_name="School Name")
    motto = models.CharField(max_length=255, blank=True, verbose_name="Motto")
    logo = models.ImageField(upload_to="branding/", blank=True, null=True, verbose_name="Logo")
    phone_number = models.CharField(max_length=20, blank=True, verbose_name="Phone Number")
    email = models.EmailField(blank=True, verbose_name="Email")
    address = models.CharField(max_length=255, blank=True, verbose_name="Address")
    website = models.URLField(blank=True, verbose_name="Website")
    footer_text = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Footer Text",
    )
    current_academic_year = models.ForeignKey(
        AcademicYear, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="Current Academic Year"
    )
    report_footer = models.TextField(blank=True, verbose_name="Report Footer")
    school_start_time = models.TimeField(null=True, blank=True, verbose_name="School Start Time")

    class Meta:
        verbose_name = "School Profile"
        verbose_name_plural = "School Profile"

    def __str__(self) -> str:
        return self.school_name

    @classmethod
    def get(cls) -> "SchoolProfile":
        profile, _ = cls.objects.get_or_create(pk=1)
        return profile


class AcademicConfiguration(BaseModel):
    """Singleton controlling academic scoring defaults."""

    current_term = models.ForeignKey(
        Term, on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="Current Term"
    )
    class_score_max = models.PositiveIntegerField(default=40, verbose_name="Max Class Score")
    exam_score_max = models.PositiveIntegerField(default=60, verbose_name="Max Exam Score")
    pass_mark = models.PositiveIntegerField(default=50, verbose_name="Pass Mark")
    promotion_threshold = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("45.00"),
        verbose_name="Promotion Threshold",
        help_text="The cumulative score at or above which a student is promoted; below it they are demoted.",
    )
    auto_rollover = models.BooleanField(default=False, verbose_name="Auto Rollover Next Year")
    attendance_grace_minutes = models.PositiveIntegerField(default=0, verbose_name="Late Arrival Grace (minutes)")

    class Meta:
        verbose_name = "Academic Configuration"
        verbose_name_plural = "Academic Configuration"

    def __str__(self) -> str:
        return f"Academic Configuration (pass mark {self.pass_mark}, promotion threshold {self.promotion_threshold})"

    @classmethod
    def get(cls) -> "AcademicConfiguration":
        config, _ = cls.objects.get_or_create(pk=1)
        return config


class AdmissionNumberConfig(BaseModel):
    """Singleton controlling how student admission numbers are generated."""

    prefix = models.CharField(max_length=10, default="EBS", verbose_name="Prefix")
    include_year = models.BooleanField(default=True, verbose_name="Include Year")
    starting_number = models.PositiveIntegerField(default=1, verbose_name="Starting Number")
    digit_padding = models.PositiveIntegerField(default=4, verbose_name="Digit Padding")

    class Meta:
        verbose_name = "Admission Number Configuration"
        verbose_name_plural = "Admission Number Configuration"

    def __str__(self) -> str:
        return f"Admission Number Configuration ({self.prefix})"

    @classmethod
    def get(cls) -> "AdmissionNumberConfig":
        config, _ = cls.objects.get_or_create(pk=1)
        return config

    def format_number(self, sequence: int, year: int) -> str:
        """Format a sequence into an admission number, e.g. EBS-2026-0001."""
        parts = []
        if self.prefix:
            parts.append(self.prefix)
        if self.include_year:
            parts.append(str(year))
        parts.append(str(sequence).zfill(self.digit_padding))
        return "-".join(parts)


class EmployeeNumberConfig(BaseModel):
    """Singleton controlling how teacher employee numbers are generated."""

    prefix = models.CharField(max_length=10, default="TCH", verbose_name="Prefix")
    include_year = models.BooleanField(default=True, verbose_name="Include Year")
    starting_number = models.PositiveIntegerField(default=1, verbose_name="Starting Number")
    digit_padding = models.PositiveIntegerField(default=4, verbose_name="Digit Padding")

    class Meta:
        verbose_name = "Employee Number Configuration"
        verbose_name_plural = "Employee Number Configuration"

    def __str__(self) -> str:
        return f"Employee Number Configuration ({self.prefix})"

    @classmethod
    def get(cls) -> "EmployeeNumberConfig":
        config, _ = cls.objects.get_or_create(pk=1)
        return config

    def format_number(self, sequence: int, year: int) -> str:
        """Format a sequence into an employee number, e.g. TCH-2026-0001."""
        parts = []
        if self.prefix:
            parts.append(self.prefix)
        if self.include_year:
            parts.append(str(year))
        parts.append(str(sequence).zfill(self.digit_padding))
        return "-".join(parts)


class SystemPreference(BaseModel):
    """A key/value system setting with display metadata."""

    class ValueType(models.TextChoices):
        STRING = "STRING", "String"
        INTEGER = "INTEGER", "Integer"
        FLOAT = "FLOAT", "Decimal"
        BOOLEAN = "BOOLEAN", "Boolean"

    class Group(models.TextChoices):
        GENERAL = "GENERAL", "General"
        NOTIFICATION = "NOTIFICATION", "Notifications"
        SECURITY = "SECURITY", "Security"
        ACADEMIC = "ACADEMIC", "Academic"

    key = models.CharField(max_length=100, unique=True, verbose_name="Key")
    value = models.CharField(max_length=500, blank=True, verbose_name="Value")
    value_type = models.CharField(max_length=10, choices=ValueType.choices, default=ValueType.STRING, verbose_name="Value Type")
    group = models.CharField(max_length=20, choices=Group.choices, default=Group.GENERAL, verbose_name="Group")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")
    is_editable = models.BooleanField(default=True, verbose_name="Editable")

    class Meta:
        ordering = ["group", "key"]
        verbose_name = "System Preference"
        verbose_name_plural = "System Preferences"

    def __str__(self) -> str:
        return f"{self.key} = {self.value}"

    @classmethod
    def get(cls, key: str, default: str = "") -> str:
        try:
            return cls.objects.get(key=key).value
        except cls.DoesNotExist:
            return default

    def typed_value(self):
        if self.value_type == self.ValueType.BOOLEAN:
            return self.value.lower() in ("1", "true", "yes", "on")
        if self.value_type == self.ValueType.INTEGER:
            try:
                return int(self.value)
            except (TypeError, ValueError):
                return 0
        if self.value_type == self.ValueType.FLOAT:
            try:
                return float(self.value)
            except (TypeError, ValueError):
                return 0.0
        return self.value


class UserPreference(BaseModel):
    """Per-user UI preferences (single row per user)."""

    class Theme(models.TextChoices):
        LIGHT = "LIGHT", "Light"
        DARK = "DARK", "Dark"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="settings_prefs", verbose_name="User")
    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.LIGHT, verbose_name="Theme")
    items_per_page = models.PositiveIntegerField(default=12, verbose_name="Items Per Page")
    compact_sidebar = models.BooleanField(default=False, verbose_name="Compact Sidebar")
    two_factor_enabled = models.BooleanField(default=False, verbose_name="Two-Factor Authentication Enabled")

    class Meta:
        verbose_name = "User Preference"
        verbose_name_plural = "User Preferences"

    def __str__(self) -> str:
        return f"{self.user} preferences"

    @classmethod
    def get(cls, user) -> "UserPreference":
        preference, _ = cls.objects.get_or_create(user=user)
        return preference


class PasswordPolicy(BaseModel):
    """Singleton password strength policy applied across the system."""

    min_length = models.PositiveIntegerField(default=8, verbose_name="Minimum Length")
    require_uppercase = models.BooleanField(default=True, verbose_name="Require Uppercase")
    require_lowercase = models.BooleanField(default=True, verbose_name="Require Lowercase")
    require_digit = models.BooleanField(default=True, verbose_name="Require Digit")
    require_special = models.BooleanField(default=True, verbose_name="Require Special Character")
    max_age_days = models.PositiveIntegerField(default=0, verbose_name="Max Age (days, 0 = never)")
    history_count = models.PositiveIntegerField(default=0, verbose_name="Password History (count)")
    attempts_before_lockout = models.PositiveIntegerField(default=5, verbose_name="Attempts Before Lockout")
    lockout_minutes = models.PositiveIntegerField(default=15, verbose_name="Lockout Duration (minutes)")

    class Meta:
        verbose_name = "Password Policy"
        verbose_name_plural = "Password Policy"

    def __str__(self) -> str:
        return f"Password Policy (min {self.min_length})"

    @classmethod
    def get(cls) -> "PasswordPolicy":
        policy, _ = cls.objects.get_or_create(pk=1)
        return policy


class LoginActivity(BaseModel):
    """A dedicated record of a login attempt (successful or failed)."""

    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"
        LOCKED = "LOCKED", "Locked"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="login_activities", verbose_name="User"
    )
    username_attempt = models.CharField(max_length=150, blank=True, verbose_name="Username Attempted")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUCCESS, verbose_name="Status")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="IP Address")
    user_agent = models.CharField(max_length=255, blank=True, verbose_name="User Agent")
    attempted_at = models.DateTimeField(auto_now_add=True, verbose_name="Attempted At")

    class Meta:
        ordering = ["-attempted_at"]
        verbose_name = "Login Activity"
        verbose_name_plural = "Login Activity"

    def __str__(self) -> str:
        who = self.user or self.username_attempt or "unknown"
        return f"{who} - {self.status} - {self.attempted_at:%Y-%m-%d %H:%M}"


class BackupRecord(BaseModel):
    """A database backup produced by the backup engine."""

    class Status(models.TextChoices):
        RUNNING = "RUNNING", "Running"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"

    filename = models.CharField(max_length=255, verbose_name="Filename")
    backup_file = models.FileField(upload_to="backups/", blank=True, verbose_name="Backup File")
    size_bytes = models.PositiveBigIntegerField(default=0, verbose_name="Size (bytes)")
    kind = models.CharField(max_length=20, default="SQLITE", verbose_name="Backup Kind")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUCCESS, verbose_name="Status")
    notes = models.CharField(max_length=255, blank=True, verbose_name="Notes")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="backups", verbose_name="Created By"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Backup Record"
        verbose_name_plural = "Backup Records"

    def __str__(self) -> str:
        return self.filename


class LoginSlide(BaseModel):
    """A background image shown on the login page slideshow."""

    image = models.ImageField(upload_to="login_slides/", verbose_name="Image")
    caption = models.CharField(max_length=200, blank=True, verbose_name="Caption")
    order = models.PositiveIntegerField(default=0, verbose_name="Order")

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = "Login Slide"
        verbose_name_plural = "Login Slides"

    def __str__(self) -> str:
        return self.caption or f"Slide {self.pk} ({self.image.name})"


class GradeScheme(BaseModel):
    """A named grading scheme (e.g. WAEC, Ghana Standard)."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Scheme Name")
    is_active = models.BooleanField(default=False, verbose_name="Active")

    class Meta:
        ordering = ["-is_active", "name"]
        verbose_name = "Grade Scheme"
        verbose_name_plural = "Grade Schemes"

    def __str__(self) -> str:
        return self.name

    @classmethod
    def get_active(cls) -> "GradeScheme | None":
        return cls.objects.filter(is_active=True).first()


class GradeBand(BaseModel):
    """A score range within a grade scheme, e.g. 85-100 → A+."""

    scheme = models.ForeignKey(GradeScheme, on_delete=models.CASCADE, related_name="bands", verbose_name="Grade Scheme")
    min_score = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Minimum Score")
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("100"), verbose_name="Maximum Score")
    grade = models.CharField(max_length=10, verbose_name="Grade")
    remark = models.CharField(max_length=100, verbose_name="Remark")

    class Meta:
        ordering = ["-min_score"]
        verbose_name = "Grade Band"
        verbose_name_plural = "Grade Bands"
        unique_together = ("scheme", "grade")

    def __str__(self) -> str:
        return f"{self.grade} ({self.min_score}-{self.max_score}) — {self.remark}"
