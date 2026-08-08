"""Reusable class-based view mixins for EBSMS modules.

Every list view in the project inherits from :class:`EBSMSListView` so that
search, filtering, pagination, and breadcrumbs behave consistently.
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.views.generic import ListView, View
from django.views.generic.edit import CreateView, DeleteView, UpdateView

from .models import AuditLog


class EBSPermissionMixin(PermissionRequiredMixin):
    """``PermissionRequiredMixin`` that is a no-op when ``permission_required``
    is unset, so existing views keep working without an explicit permission.

    Authenticated users lacking the permission get a 403; anonymous users are
    still redirected to the login page by ``LoginRequiredMixin``."""

    def get_permission_required(self):
        if self.permission_required is None:
            return ()
        return super().get_permission_required()

    def has_permission(self):
        perms = self.get_permission_required()
        return not perms or self.request.user.has_perms(perms)


class EBSMSListView(LoginRequiredMixin, EBSPermissionMixin, ListView):
    """List view with search, filtering, pagination, and generic columns."""

    paginate_by = 12
    search_fields = ()
    filter_choices = {}
    module_name = ""
    extra_breadcrumbs = ()
    columns = ()
    row_urls = {}
    add_url_name = None
    delete_all_url_name = None

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        if q and self.search_fields:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f"{field}__icontains": q})
            qs = qs.filter(query)
        for field in self.filter_choices:
            value = self.request.GET.get(field, "").strip()
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        context["filter_values"] = {
            field: self.request.GET.get(field, "").strip() for field in self.filter_choices
        }
        context["filter_choices"] = self.filter_choices
        context["columns"] = self.columns
        context["row_urls"] = self.row_urls
        context["add_url_name"] = self.add_url_name
        context["delete_all_url_name"] = self.delete_all_url_name
        context["page_title"] = self.module_name
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), *self.extra_breadcrumbs, (self.module_name, None)]
        return context


class EBSMSFormViewMixin:
    """Shared context helpers for create/update views."""

    module_name = ""
    module_url_name = ""
    extra_breadcrumbs = ()

    def _crumbs(self, action):
        crumbs = [("Home", "dashboard:index"), *self.extra_breadcrumbs]
        if self.module_url_name:
            crumbs.append((self.module_name, self.module_url_name))
        crumbs.append((f"{action} {self.module_name or 'Record'}", None))
        return crumbs


class EBSMSCreateView(LoginRequiredMixin, EBSPermissionMixin, EBSMSFormViewMixin, CreateView):
    """Create view that audits the action and shows a success message."""

    audit_action = AuditLog.Action.CREATE

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Add {self.module_name or 'Record'}"
        context["page_breadcrumbs"] = self._crumbs("Add")
        context["cancel_url_name"] = self.module_url_name
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"{self.module_name} created successfully.")
        AuditLog.record(
            user=self.request.user,
            action=self.audit_action,
            model_name=self.model.__name__,
            object_id=self.object.pk,
            description=f"Created {self.model._meta.verbose_name} '{self.object}'.",
        )
        return response


class EBSMSUpdateView(LoginRequiredMixin, EBSPermissionMixin, EBSMSFormViewMixin, UpdateView):
    """Update view that audits the action and shows a success message."""

    audit_action = AuditLog.Action.UPDATE

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Edit {self.module_name or 'Record'}"
        context["page_breadcrumbs"] = self._crumbs("Edit")
        context["cancel_url_name"] = self.module_url_name
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"{self.module_name} updated successfully.")
        AuditLog.record(
            user=self.request.user,
            action=self.audit_action,
            model_name=self.model.__name__,
            object_id=self.object.pk,
            description=f"Updated {self.model._meta.verbose_name} '{self.object}'.",
        )
        return response


class EBSMSDeleteView(LoginRequiredMixin, EBSPermissionMixin, EBSMSFormViewMixin, DeleteView):
    """Delete view that audits the action and redirects back to the list."""

    audit_action = AuditLog.Action.DELETE

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Confirm Deletion"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), (self.module_name, None), ("Confirm Deletion", None)]
        context["cancel_url_name"] = self.module_url_name
        return context

    def form_valid(self, form):
        obj = self.get_object()
        obj_pk = obj.pk
        label = str(obj)
        response = super().form_valid(form)
        AuditLog.record(
            user=self.request.user,
            action=self.audit_action,
            model_name=self.model.__name__,
            object_id=obj_pk,
            description=f"Deleted {self.model._meta.verbose_name} '{label}'.",
        )
        messages.success(self.request, f"{self.module_name} deleted.")
        return response


class ToggleActiveView(LoginRequiredMixin, EBSPermissionMixin, View):
    """Toggle the ``is_active`` flag on a model and return to its list."""

    module_name = ""
    list_url_name = ""

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.is_active = not obj.is_active
        obj.save(update_fields=["is_active", "updated_at"])
        state = "activated" if obj.is_active else "archived"
        messages.success(request, f"{self.module_name} {state}.")
        return redirect(self.list_url_name)

    def get_object(self):
        from django.shortcuts import get_object_or_404

        return get_object_or_404(self.model, pk=self.kwargs["pk"])
