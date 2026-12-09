"""
The sample pages for each decorator and mixin, as a function view and a class view.

Each page shows the code of its own view, and which policies it's for. Some decorators and mixins only work under some
policies, so ACCESS_SAMPLE_PAGES in adminlte2_pdq/menu.py lists the policies of each page: the default menu shows a
page only under its policies, and the middleware handles it as a page that doesn't exist under the others.
"""

# System Imports.
from typing import Any

# Third-Party Imports.
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

# Internal Imports.
from adminlte2_pdq.decorators import (
    allow_anonymous_access,
    allow_without_permissions,
    login_required,
    permission_required,
    permission_required_one,
)
from adminlte2_pdq.mixins import (
    AllowAnonymousAccessMixin,
    AllowWithoutPermissionsMixin,
    LoginRequiredMixin,
    PermissionRequiredMixin,
)


# Module Variables.
# The permissions the permission samples need.
ALL_PERMISSIONS = ["auth.add_group", "auth.change_group", "auth.delete_group"]
ONE_OF_PERMISSIONS = ["auth.add_permission", "auth.change_permission", "auth.delete_permission"]
BOTH_ONE_OF_PERMISSIONS = ["auth.view_group", "auth.change_group"]
BOTH_ALL_PERMISSIONS = ["auth.view_user"]


# Each behavior's page title, the same as its menu text.
TITLES = {
    "login_required": "Login Required",
    "allow_anonymous_access": "Anonymous Access",
    "allow_without_permissions": "Without Permissions",
    "permission_required": "Permission Required",
    "permission_required_one": "Permission Required One",
    "both_permission_checks": "Both Permission Checks",
}


def _render(request: HttpRequest, name: str, view_kind: str) -> HttpResponse:
    """Render the sample page of a behavior, showing the function view's or the class view's code."""
    context = {"view_kind": view_kind, "sample_title": TITLES[name]}
    return render(request, f"adminlte2/samples/{name}.html", context)


class _SampleView(TemplateView):
    """A class view sample page. The behavior's template shows the class view's code."""

    sample_name = ""

    def get_template_names(self) -> list[str]:
        return [f"adminlte2/samples/{self.sample_name}.html"]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        return {**context, "view_kind": "class", "sample_title": TITLES[self.sample_name]}


# region Function views


@login_required
def sample_decorator_login_required(request: HttpRequest) -> HttpResponse:
    """The login_required decorator, for the loose policy."""
    return _render(request, "login_required", "function")


@allow_anonymous_access
def sample_decorator_allow_anonymous_access(request: HttpRequest) -> HttpResponse:
    """The allow_anonymous_access decorator, for the login required and strict policies."""
    return _render(request, "allow_anonymous_access", "function")


@allow_without_permissions
def sample_decorator_allow_without_permissions(request: HttpRequest) -> HttpResponse:
    """The allow_without_permissions decorator, for the strict policy."""
    return _render(request, "allow_without_permissions", "function")


@permission_required(ALL_PERMISSIONS)
def sample_decorator_permission_required(request: HttpRequest) -> HttpResponse:
    """The permission_required decorator, for every policy."""
    return _render(request, "permission_required", "function")


@permission_required_one(ONE_OF_PERMISSIONS)
def sample_decorator_permission_required_one(request: HttpRequest) -> HttpResponse:
    """The permission_required_one decorator, for every policy."""
    return _render(request, "permission_required_one", "function")


@permission_required_one(BOTH_ONE_OF_PERMISSIONS)
@permission_required(BOTH_ALL_PERMISSIONS)
def sample_decorator_both_permission_checks(request: HttpRequest) -> HttpResponse:
    """The permission_required_one and permission_required decorators together, for every policy."""
    return _render(request, "both_permission_checks", "function")


# endregion Function views


# region Class views


class SampleMixinLoginRequiredView(LoginRequiredMixin, _SampleView):
    """LoginRequiredMixin, for the loose policy."""

    sample_name = "login_required"


class SampleMixinAllowAnonymousAccessView(AllowAnonymousAccessMixin, _SampleView):
    """AllowAnonymousAccessMixin, for the login required and strict policies."""

    sample_name = "allow_anonymous_access"


class SampleMixinAllowWithoutPermissionsView(AllowWithoutPermissionsMixin, _SampleView):
    """AllowWithoutPermissionsMixin, for the strict policy."""

    sample_name = "allow_without_permissions"


class SampleMixinPermissionRequiredView(PermissionRequiredMixin, _SampleView):
    """PermissionRequiredMixin with permission_required, for every policy."""

    permission_required = ALL_PERMISSIONS
    sample_name = "permission_required"


class SampleMixinPermissionRequiredOneView(PermissionRequiredMixin, _SampleView):
    """PermissionRequiredMixin with permission_required_one, for every policy."""

    permission_required_one = ONE_OF_PERMISSIONS
    sample_name = "permission_required_one"


class SampleMixinBothPermissionChecksView(PermissionRequiredMixin, _SampleView):
    """PermissionRequiredMixin with permission_required_one and permission_required together, for every policy."""

    permission_required_one = BOTH_ONE_OF_PERMISSIONS
    permission_required = BOTH_ALL_PERMISSIONS
    sample_name = "both_permission_checks"


# endregion Class views
