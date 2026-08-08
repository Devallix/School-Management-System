"""Views for the accounts application."""

import string

from django.contrib import messages
from django.contrib.auth import get_user_model, logout as auth_logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.crypto import get_random_string
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.mixins import EBSPermissionMixin

from .forms import LoginForm, ProfileUpdateForm, RoleForm, UserCreateForm, UserUpdateForm
from .models import Role
from .permissions import permission_required

User = get_user_model()


class LoginPageView(LoginView):
    """Custom login view using the EBSMS premium template."""

    authentication_form = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


def logout_view(request):
    """Log the user out securely and redirect to the login page."""
    auth_logout(request)
    return HttpResponseRedirect(reverse_lazy("accounts:login"))


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Let the logged-in user edit their own profile details."""

    model = User
    form_class = ProfileUpdateForm
    template_name = "accounts/profile.html"
    context_object_name = "profile_user"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Your profile was updated successfully.")
        return super().form_valid(form)


@permission_required("accounts.view_customuser")
def user_list(request):
    """List, search, and filter user accounts with pagination."""
    q = request.GET.get("q", "").strip()
    role_filter = request.GET.get("role", "").strip()
    status_filter = request.GET.get("status", "").strip()

    users = User.objects.select_related("role").all()
    if q:
        users = users.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(username__icontains=q)
            | Q(email__icontains=q)
        )
    if role_filter:
        users = users.filter(role_id=role_filter)
    if status_filter == "active":
        users = users.filter(is_active=True)
    elif status_filter == "inactive":
        users = users.filter(is_active=False)

    paginator = Paginator(users, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "accounts/user_list.html",
        {
            "page_obj": page_obj,
            "users": page_obj,
            "roles": Role.objects.filter(is_active=True),
            "query": q,
            "role_filter": role_filter,
            "status_filter": status_filter,
            "page_title": "Users",
            "page_breadcrumbs": [("Home", "dashboard:index"), ("Users", None)],
        },
    )


class UserCreateView(LoginRequiredMixin, EBSPermissionMixin, CreateView):
    """Create a new user account."""

    model = User
    form_class = UserCreateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")
    permission_required = "accounts.add_customuser"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["requesting_user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(
            self.request, f"User '{form.instance.username}' created successfully."
        )
        return super().form_valid(form)


class UserUpdateView(LoginRequiredMixin, EBSPermissionMixin, UpdateView):
    """Update an existing user account."""

    model = User
    form_class = UserUpdateForm
    template_name = "accounts/user_form.html"
    context_object_name = "user_object"
    permission_required = "accounts.change_customuser"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["requesting_user"] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse_lazy("accounts:user_detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        messages.success(
            self.request, f"User '{form.instance.username}' updated successfully."
        )
        return super().form_valid(form)


class UserDetailView(LoginRequiredMixin, EBSPermissionMixin, DetailView):
    """Show the details of a single user account."""

    model = User
    template_name = "accounts/user_detail.html"
    context_object_name = "user_object"
    permission_required = "accounts.view_customuser"


def _generate_password(length: int = 14) -> str:
    """Return a cryptographically random password that passes validators."""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return get_random_string(length, alphabet)


@permission_required("accounts.change_customuser")
def user_toggle_active(request, pk):
    """Activate or deactivate a user account."""
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("accounts:user_list")
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    state = "activated" if user.is_active else "deactivated"
    messages.success(request, f"User '{user.username}' {state}.")
    return redirect("accounts:user_list")


@permission_required("accounts.change_customuser")
def user_reset_password(request, pk):
    """Reset a user's password to a random value and show it to the admin."""
    user = get_object_or_404(User, pk=pk)
    new_password = _generate_password()
    user.set_password(new_password)
    user.save(update_fields=["password"])
    messages.success(
        request,
        f"Password for '{user.username}' reset. Temporary password: {new_password}",
    )
    return redirect("accounts:user_list")


@permission_required("accounts.delete_customuser")
def user_delete(request, pk):
    """Permanently delete a user account."""
    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect("accounts:user_list")
    username = user.username
    user.delete()
    messages.success(request, f"User '{username}' deleted.")
    return redirect("accounts:user_list")


@permission_required("accounts.view_role")
def role_list(request):
    """List, search, and paginate user roles with their user counts."""
    q = request.GET.get("q", "").strip()
    roles = Role.objects.annotate(user_count=Count("users")).order_by("name")
    if q:
        roles = roles.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        )

    paginator = Paginator(roles, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "accounts/role_list.html",
        {
            "page_obj": page_obj,
            "roles": page_obj,
            "query": q,
            "page_title": "Roles",
            "page_breadcrumbs": [
                ("Home", "dashboard:index"),
                ("Users", "accounts:user_list"),
                ("Roles", None),
            ],
        },
    )


class RoleCreateView(LoginRequiredMixin, EBSPermissionMixin, CreateView):
    """Create a new role and select its dashboard permissions."""

    model = Role
    form_class = RoleForm
    template_name = "accounts/role_form.html"
    success_url = reverse_lazy("accounts:role_list")
    permission_required = "accounts.add_role"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        context["selected_permissions"] = _selected_permission_ids(form)
        context["page_title"] = "Add Role"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Users", "accounts:user_list"),
            ("Roles", "accounts:role_list"),
            ("Add Role", None),
        ]
        context["cancel_url_name"] = "accounts:role_list"
        return context

    def form_valid(self, form):
        messages.success(
            self.request, f"Role '{form.instance.name}' created successfully."
        )
        return super().form_valid(form)


class RoleUpdateView(LoginRequiredMixin, EBSPermissionMixin, UpdateView):
    """Update a role and its dashboard permissions."""

    model = Role
    form_class = RoleForm
    template_name = "accounts/role_form.html"
    success_url = reverse_lazy("accounts:role_list")
    permission_required = "accounts.change_role"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        context["selected_permissions"] = _selected_permission_ids(form)
        context["page_title"] = f"Edit Role: {self.object.name}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Users", "accounts:user_list"),
            ("Roles", "accounts:role_list"),
            (self.object.name, None),
        ]
        context["cancel_url_name"] = "accounts:role_list"
        return context

    def form_valid(self, form):
        messages.success(
            self.request, f"Role '{form.instance.name}' updated successfully."
        )
        return super().form_valid(form)


def _selected_permission_ids(form) -> list:
    """Return the currently selected permission pks as strings for the template."""
    return [str(pk) for pk in (form["permissions"].value() or [])]


@permission_required("accounts.change_role")
def role_toggle_active(request, pk):
    """Activate or archive a role."""
    role = get_object_or_404(Role, pk=pk)
    role.is_active = not role.is_active
    role.save(update_fields=["is_active", "updated_at"])
    state = "activated" if role.is_active else "archived"
    messages.success(request, f"Role '{role.name}' {state}.")
    return redirect("accounts:role_list")


@permission_required("accounts.delete_role")
def role_delete(request, pk):
    """Delete a role unless users are still assigned to it."""
    role = get_object_or_404(Role, pk=pk)
    if role.users.exists():
        messages.error(
            request,
            f"Cannot delete role '{role.name}' - it is assigned to "
            f"{role.users.count()} user(s). Reassign or deactivate them first.",
        )
        return redirect("accounts:role_list")
    name = role.name
    role.delete()
    messages.success(request, f"Role '{name}' deleted.")
    return redirect("accounts:role_list")
