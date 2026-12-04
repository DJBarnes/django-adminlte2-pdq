"""Django AdminLte2Pdq package mixins."""

# System Imports.
from collections.abc import Iterable
from typing import Any, ClassVar

# Third-Party Imports.
from django.contrib.auth.mixins import (
    AccessMixin,
    LoginRequiredMixin as DjangoLoginRequiredMixin,
    PermissionRequiredMixin as DjangoPermissionRequiredMixin,
)
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest
from django.http.response import HttpResponseBase
from django.shortcuts import redirect
from django.urls import reverse_lazy

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings


class _LoginNextMixin(AccessMixin):
    """Leaves "next" out of the login redirect when ADMINLTE2_USE_LOGIN_NEXT is False."""

    def get_redirect_field_name(self) -> str | None:
        """The query parameter for the page to return to after login, or None for no parameter."""
        if not app_settings.USE_LOGIN_NEXT:
            return None
        return super().get_redirect_field_name()


class AllowAnonymousAccessMixin:
    """Mixin for strict mode, that defines a view can be accessed without login.

    General logic comes from the login_required project decorator.
    """

    # Pdq data processing dict.
    admin_pdq_data: ClassVar[dict[str, Any]] = {
        "decorator_name": "allow_anonymous_access",
        "allow_anonymous_access": True,
        "login_required": False,
        "allow_without_permissions": False,
    }

    subclasses: ClassVar[list[str]] = []

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Hook to record all classes that inherit this mixin.

        Solution from: https://stackoverflow.com/a/50099920
        """
        super().__init_subclass__(**kwargs)
        cls.subclasses.append(cls.__name__)


class LoginRequiredMixin(_LoginNextMixin, DjangoLoginRequiredMixin):
    """Mixin for views that defines login is required."""

    # Pdq data processing dict.
    admin_pdq_data: ClassVar[dict[str, Any]] = {
        "decorator_name": "login_required",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": False,
    }

    subclasses: ClassVar[list[str]] = []

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Hook to record all classes that inherit this mixin.

        Solution from: https://stackoverflow.com/a/50099920
        """
        super().__init_subclass__(**kwargs)
        cls.subclasses.append(cls.__name__)


class AllowWithoutPermissionsMixin(_LoginNextMixin, DjangoLoginRequiredMixin):
    """Mixin for strict mode, that defines a view which requires login, but no permissions.

    A view that is also in a login whitelist doesn't require login, so anyone can access it.
    The middleware tells the view whether it is login whitelisted.

    General logic comes from the login_required project decorator.
    """

    # Pdq data processing dict.
    admin_pdq_data: ClassVar[dict[str, Any]] = {
        "decorator_name": "allow_without_permissions",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": True,
    }

    subclasses: ClassVar[list[str]] = []

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Hook to record all classes that inherit this mixin.

        Solution from: https://stackoverflow.com/a/50099920
        """
        super().__init_subclass__(**kwargs)
        cls.subclasses.append(cls.__name__)

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        """Skip the login check for login whitelisted views."""
        if getattr(request, "admin_pdq_login_whitelisted", False):
            # Skips DjangoLoginRequiredMixin's dispatch, to the view's. ty can't see the view class in the MRO.
            return super(DjangoLoginRequiredMixin, self).dispatch(  # ty: ignore[missing-attribute]
                request, *args, **kwargs
            )
        return super().dispatch(request, *args, **kwargs)


class PermissionRequiredMixin(_LoginNextMixin, DjangoPermissionRequiredMixin):
    """Mixin for views that defines permissions are required."""

    # Values for user to override.
    permission_required_one: str | list[str] | tuple[str, ...] | None = None  # Must have one, if any.
    permission_required: str | list[str] | tuple[str, ...] | None = None  # Must have all, if any. Same as Django.

    # Set by Django's View, for the request being handled.
    request: HttpRequest

    # Pdq data processing dict.
    admin_pdq_data: ClassVar[dict[str, Any]] = {
        "decorator_name": "permission_required",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": False,
    }

    subclasses: ClassVar[list[str]] = []

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Hook to record all classes that inherit this mixin.

        Solution from: https://stackoverflow.com/a/50099920
        """
        super().__init_subclass__(**kwargs)
        cls.subclasses.append(cls.__name__)

    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        # Override to always redirect to home in event of permission failure
        # unless the user specifically wants to regain the default behavior.
        # Default behavior is to redirect to login if unauthenticated, and
        # raise forbidden view otherwise.
        if not self.has_permission():
            # Failed permission checks.
            # Determine if path is 403 fuzzy whitelisted.
            path_is_403_fuzzy_whitelisted = self.path_starts_with_whitelist_entry(
                request.path, app_settings.SERVE_403_FUZZY_WHITELIST
            )
            # If the path should skip 403 handling, use default, otherwise, redirect to home
            if path_is_403_fuzzy_whitelisted or not app_settings.REDIRECT_TO_HOME_ON_403:
                return self.handle_no_permission()
            else:
                return redirect(reverse_lazy(app_settings.HOME_ROUTE))

        return super().dispatch(request, *args, **kwargs)

    def has_permission(self) -> bool:
        """Check request user matches permission criteria."""

        # Sanitize permission data and update class values.
        perms_all, perms_one = self.get_permission_required()

        # Otherwise, at least one is defined.
        # Default to the opposite of starting point.
        # That way if either is None, it's automatically passing.
        # Otherwise it needs to pass checks.
        passes_perms_one = not bool(perms_one)
        passes_perms_all = not bool(perms_all)

        # Set by Django's AuthenticationMiddleware, which HttpRequest's type doesn't know about.
        user = self.request.user  # ty: ignore[missing-attribute]

        if perms_one:
            # View is "one of permissions" format. Return on first found one.
            for perm in perms_one:
                if user.has_perm(perm):
                    passes_perms_one = True

        # Actually process permissions.
        if perms_all and user.has_perms(perms_all):
            # User has all permissions and view is "all permissions" format.
            passes_perms_all = True

        # Return combination of both checks. Must pass both to pass.
        return passes_perms_one and passes_perms_all

    def get_permission_required(self) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Override this method to override permission attributes.
        Must return a tuple of two iterables: (perms_all, perms_one)
        """

        # Raise error if neither of expected attributes defined.
        if self.permission_required is None and self.permission_required_one is None:
            class_name = self.__class__.__name__
            error_message = (
                f"{class_name} uses the PermissionRequiredMixin mixin but is missing permission "
                "permission attributes. To fix this, define either the "
                f"{class_name}.permission_required or "
                f"{class_name}.permission_required_one attributes. Or override "
                f"{class_name}.get_permission_required() to change how the mixin functions."
            )
            raise ImproperlyConfigured(error_message)

        # Set some defaults
        unknown_perms_one_type = False
        unknown_perms_all_type = False

        # Sanitize permission_required.
        if isinstance(self.permission_required, str):
            perms_all = (self.permission_required,)
        elif isinstance(self.permission_required, (list, tuple)):
            perms_all = tuple(self.permission_required)
        else:
            # Need to allow "other" in case user is provided permission_required_one.
            perms_all = tuple()
            unknown_perms_all_type = self.permission_required is not None

        # Sanitize permission_required_one.
        if isinstance(self.permission_required_one, str):
            perms_one = (self.permission_required_one,)
        elif isinstance(self.permission_required_one, (list, tuple)):
            perms_one = tuple(self.permission_required_one)
        else:
            # Need to allow "other" in case user is provided permission_required.
            perms_one = tuple()
            unknown_perms_one_type = self.permission_required_one is not None

        # If neither of the perms are set correctly, raise error
        if unknown_perms_all_type or unknown_perms_one_type:
            incorrect_type = self.permission_required or self.permission_required_one
            # Is other type. Raise error.
            raise TypeError(f"Unknown type ({type(incorrect_type)}) for permission. Expected list, tuple, or string.")

        return perms_all, perms_one

    def path_starts_with_whitelist_entry(self, path: str, whitelist: Iterable[str]) -> bool:
        """Determine if a path starts with an entry in a given whitelist"""
        whitelisted = False
        for entry in whitelist:
            if path and path.startswith(entry):
                whitelisted = True
        return whitelisted


# Limit imports from this file.
__all__ = [
    "AllowAnonymousAccessMixin",
    "AllowWithoutPermissionsMixin",
    "LoginRequiredMixin",
    "PermissionRequiredMixin",
]
