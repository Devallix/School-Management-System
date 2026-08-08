"""Forms for the accounts application."""

from email.mime.image import MIMEImage

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, UserCreationForm
from django.contrib.auth.models import Permission
from django.core.mail import EmailMultiAlternatives
from django.template import loader

from .models import Role

User = get_user_model()

#: App labels whose permissions are offered when editing a role.
PROJECT_APPS = [
    "accounts",
    "academics",
    "analytics",
    "attendance",
    "core",
    "finance",
    "library",
    "promotions",
    "results",
    "settings_app",
    "students",
    "teachers",
    "teacher_workspace",
]


def _role_permission_queryset():
    """Return every project permission, grouped-ready by app."""
    return (
        Permission.objects.select_related("content_type")
        .filter(content_type__app_label__in=PROJECT_APPS)
        .order_by("content_type__app_label", "content_type__model")
    )


class LoginForm(AuthenticationForm):
    """Custom login form with username/email support and placeholders."""

    username = forms.CharField(
        label="Username or Email",
        widget=forms.TextInput(
            attrs={"placeholder": "Enter your username or email", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={"placeholder": "Enter your password", "autocomplete": "current-password"}
        ),
    )


class ProfileUpdateForm(forms.ModelForm):
    """Form for a user to update their own profile details."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone_number", "address", "profile_picture"]
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "First name"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Last name"}),
            "email": forms.EmailInput(attrs={"placeholder": "name@ebenezer.edu.gh"}),
            "phone_number": forms.TextInput(attrs={"placeholder": "+233 24 000 0000"}),
            "address": forms.TextInput(attrs={"placeholder": "Residential address"}),
        }


class UserCreateForm(UserCreationForm):
    """Form used by administrators to create a new user account."""

    role = forms.ModelChoiceField(
        queryset=Role.objects.filter(is_active=True),
        required=False,
        label="Role",
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "address",
            "role",
            "is_superuser",
            "is_staff",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):
        self.requesting_user = kwargs.pop("requesting_user", None)
        super().__init__(*args, **kwargs)
        self.fields["is_superuser"].help_text = (
            "Grants the user full administrator access, including the Teacher Workspace."
        )
        if not getattr(self.requesting_user, "is_superuser", False):
            self.fields.pop("is_superuser")

    def save(self, commit=True):
        user = super().save(commit=False)
        if "is_superuser" not in self.fields:
            user.is_superuser = False
        if commit:
            user.save()
            self.save_m2m()
        return user


class UserUpdateForm(forms.ModelForm):
    """Form used by administrators to update an existing user account."""

    role = forms.ModelChoiceField(
        queryset=Role.objects.filter(is_active=True),
        required=False,
        label="Role",
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "address",
            "profile_picture",
            "role",
            "is_superuser",
            "is_active",
            "is_staff",
        ]

    def __init__(self, *args, **kwargs):
        self.requesting_user = kwargs.pop("requesting_user", None)
        super().__init__(*args, **kwargs)
        if not getattr(self.requesting_user, "is_superuser", False):
            self.fields.pop("is_superuser")

    def clean_is_superuser(self):
        value = self.cleaned_data["is_superuser"]
        if value is not True and self.instance.pk == getattr(self.requesting_user, "pk", None):
            raise forms.ValidationError("You cannot remove superuser status from your own account.")
        if value is not True and self.instance.is_superuser:
            superusers = User.objects.filter(is_superuser=True).exclude(pk=self.instance.pk)
            if not superusers.exists():
                raise forms.ValidationError("You cannot demote the last remaining superuser.")
        return value


class RoleForm(forms.ModelForm):
    """Create or edit a role and the dashboard features it may access."""

    permissions = forms.ModelMultipleChoiceField(
        queryset=_role_permission_queryset(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Permissions",
        help_text="Tick the dashboard features this role is allowed to access.",
    )

    class Meta:
        model = Role
        fields = ["name", "description", "permissions"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Role.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("A role with this name already exists.")
        return name


class SchoolPasswordResetForm(PasswordResetForm):
    """Django's reset form that embeds the school logo as an inline attachment.

    The logo travels inside the email (``cid:school_logo``) so it renders even
    when the site has no publicly reachable domain.
    """

    def send_mail(
        self,
        subject_template_name,
        email_template_name,
        context,
        from_email,
        to_email,
        html_email_template_name=None,
    ):
        subject = loader.render_to_string(subject_template_name, context)
        subject = "".join(subject.splitlines())
        body = loader.render_to_string(email_template_name, context)
        email_message = EmailMultiAlternatives(subject, body, from_email, [to_email])
        if html_email_template_name is not None:
            html_email = loader.render_to_string(html_email_template_name, context)
            email_message.attach_alternative(html_email, "text/html")
            self._attach_logo(email_message, context.get("school_profile"))
        email_message.send()

    @staticmethod
    def _attach_logo(email_message, profile):
        logo = getattr(profile, "logo", None) if profile else None
        if not logo or not logo.name:
            return
        try:
            with open(logo.path, "rb") as handle:
                image = MIMEImage(handle.read(), _subtype="png")
        except (FileNotFoundError, OSError, ValueError):
            return
        image.add_header("Content-ID", "<school_logo>")
        image.add_header("Content-Disposition", "inline", filename=logo.name)
        email_message.attach(image)
