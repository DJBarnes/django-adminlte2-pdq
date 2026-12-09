"""Django AdminLte2Pdq package decorators."""

# System Imports.
from collections.abc import Awaitable, Callable, Iterable
from functools import wraps
from typing import Any, Protocol, TypeVar, overload

# Third-Party Imports.
# asgiref's iscoroutinefunction, as Django 5.2 uses: on Python 3.11, inspect's doesn't see views that asgiref marks as
# async. ty reports it as deprecated, from the Python 3.11 branch of asgiref's code; use inspect's once 3.11 is dropped.
from asgiref.sync import iscoroutinefunction
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.decorators import login_required as django_login_required
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.http import HttpRequest
from django.http.response import HttpResponseBase
from django.shortcuts import redirect

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings


# A view function, sync or async. The decorators return a view of the same type.
ViewFunc = TypeVar("ViewFunc", bound=Callable[..., Any])
# One permission, such as "auth.add_group", or several.
Permissions = str | list[str] | tuple[str, ...]


class _PermissionUser(Protocol):
    """The user that the permission decorators check, for type checkers only: nothing creates or checks it at run time.

    Any user with these methods matches, such as a user model with Django's PermissionsMixin, or AnonymousUser.
    No one Django class says so: AbstractBaseUser doesn't have the permission methods.
    """

    def has_perm(self, perm: str, /) -> bool: ...

    def has_perms(self, perm_list: Iterable[str], /) -> bool: ...

    async def ahas_perm(self, perm: str, /) -> bool: ...

    async def ahas_perms(self, perm_list: Iterable[str], /) -> bool: ...


# region Utility Functions


def _login_required(
    function: Callable[..., Any], login_url: str | None = None, redirect_field_name: str | None = REDIRECT_FIELD_NAME
) -> Callable[..., Any]:
    """Django's login_required, without "next" in the redirect when ADMINLTE2_USE_LOGIN_NEXT is False.

    Django fixes redirect_field_name when the view is decorated, and the setting is read when the view is called. So
    the view is wrapped with Django's login_required twice, with and without "next", and the setting picks one.
    """
    with_next = django_login_required(function, redirect_field_name=redirect_field_name, login_url=login_url)
    without_next = django_login_required(function, redirect_field_name=None, login_url=login_url)

    if iscoroutinefunction(function):  # ty: ignore[deprecated]

        @wraps(function)
        async def wrap(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
            view = with_next if app_settings.USE_LOGIN_NEXT else without_next
            return await view(request, *args, **kwargs)

    else:

        @wraps(function)
        def wrap(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
            view = with_next if app_settings.USE_LOGIN_NEXT else without_next
            return view(request, *args, **kwargs)

    return wrap


def _permissions_required(
    function: Callable[..., Any],
    has_perms: Callable[[_PermissionUser], bool],
    ahas_perms: Callable[[_PermissionUser], Awaitable[bool]],
    login_url: str | None,
    raise_exception: bool,
) -> Callable[..., Any]:
    """Check the user's permissions as Django's permission_required does: with has_perms(user), or
    await ahas_perms(user) for an async view.

    Anonymous users go to the login page through Django's login_required, since they may have the permissions once
    logged in. A logged-in user without the permissions goes to login_url, or the home route, where Django's
    permission_required would send them to the login page. With raise_exception, both get PermissionDenied instead.
    """
    if iscoroutinefunction(function):  # ty: ignore[deprecated]

        @wraps(function)
        async def wrap(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
            # AuthenticationMiddleware sets request.user and request.auser, which HttpRequest doesn't declare.
            if await ahas_perms(await request.auser()):  # ty: ignore[missing-attribute]
                return await function(request, *args, **kwargs)
            if raise_exception:
                raise PermissionDenied
            return redirect(login_url or app_settings.HOME_ROUTE)

    else:

        @wraps(function)
        def wrap(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
            # AuthenticationMiddleware sets request.user and request.auser, which HttpRequest doesn't declare.
            if has_perms(request.user):  # ty: ignore[missing-attribute]
                return function(request, *args, **kwargs)
            if raise_exception:
                raise PermissionDenied
            return redirect(login_url or app_settings.HOME_ROUTE)

    return wrap if raise_exception else _login_required(wrap)


def _sanitize_permissions(permission: Permissions) -> tuple[str, ...]:
    """Sanitized permission values based on type."""

    if isinstance(permission, str):
        # Is str type. Assume is a single permission.
        permissions = (permission,)
    elif isinstance(permission, (list, tuple)):
        # Is iterable type. Convert to consistent format.
        permissions = tuple(permission)
    else:
        # Is other type. Raise error.
        raise TypeError(f"Unknown type ({type(permission)}) for permission. Expected list, tuple, or string.")

    return permissions


def _record_permissions(
    function: Any,
    one_of_permissions: tuple[str, ...] | None = None,
    full_permissions: tuple[str, ...] | None = None,
) -> None:
    """Record a permission decorator's permissions on the view function, for the middleware and the sidebar.

    Permission decorators can be stacked, and the view requires all of their permissions. So each one adds to the
    permissions recorded by the decorators below it. Two permission_required_one decorators can't be recorded as one
    "one of" list, so they raise ImproperlyConfigured. Use one permission_required_one with a single list instead.
    """
    recorded_one_of = getattr(function, "permission_required_one", None)
    recorded_full = getattr(function, "permission_required", None)

    if one_of_permissions and recorded_one_of:
        raise ImproperlyConfigured(
            f"The view '{function.__qualname__}' has more than one permission_required_one decorator. "
            "Use a single permission_required_one decorator with all of the permissions."
        )

    # Must have one, if any.
    function.permission_required_one = one_of_permissions or recorded_one_of
    # Must have all, if any. Same as Django.
    combined_full = tuple(dict.fromkeys((recorded_full or ()) + (full_permissions or ())))
    function.permission_required = combined_full or None


# endregion Utility Functions


@overload
def allow_anonymous_access(function: ViewFunc) -> ViewFunc: ...
@overload
def allow_anonymous_access(function: None = None) -> Callable[[ViewFunc], ViewFunc]: ...
def allow_anonymous_access(function: Callable[..., Any] | None = None) -> Any:
    """Decorator for strict mode, that defines a view can be accessed without login.

    Also adds the required logic to render the view on the sidebar template.
    """

    admin_pdq_data = {
        "decorator_name": "allow_anonymous_access",
        "allow_anonymous_access": True,
        "login_required": False,
        "allow_without_permissions": False,
    }

    def decorator(function: Any) -> Any:
        # Save values to view fetch function for middleware handling + potential debugging.
        # The view needs no wrapper: the decorator only records its data. Sync and async views are returned as they are.
        function.admin_pdq_data = admin_pdq_data
        return function

    return decorator(function) if function else decorator


@overload
def login_required(
    function: ViewFunc, redirect_field_name: str | None = "next", login_url: str | None = None
) -> ViewFunc: ...
@overload
def login_required(
    function: None = None, redirect_field_name: str | None = "next", login_url: str | None = None
) -> Callable[[ViewFunc], ViewFunc]: ...
def login_required(
    function: Callable[..., Any] | None = None, redirect_field_name: str | None = "next", login_url: str | None = None
) -> Any:
    """Decorator for views that defines login is required.

    Also adds the login required as a property to that view function.
    The property added to the view function can then be used by the sidebar
    template to know whether to render the sidebar menu item that links to that
    view function.

    Does NOT do anything if project is in "strict" mode.
    For strict mode, see one of the following decorators:
    * allow_anonymous_access
    * allow_without_permissions
    """

    admin_pdq_data = {
        "decorator_name": "login_required",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": False,
    }

    def decorator(function: Any) -> Any:

        # Save values to view fetch function for middleware handling + potential debugging.
        function.admin_pdq_data = admin_pdq_data

        return _login_required(function, login_url=login_url, redirect_field_name=redirect_field_name)

    return decorator(function) if function else decorator


@overload
def allow_without_permissions(
    function: ViewFunc, redirect_field_name: str | None = "next", login_url: str | None = None
) -> ViewFunc: ...
@overload
def allow_without_permissions(
    function: None = None, redirect_field_name: str | None = "next", login_url: str | None = None
) -> Callable[[ViewFunc], ViewFunc]: ...
def allow_without_permissions(
    function: Callable[..., Any] | None = None, redirect_field_name: str | None = "next", login_url: str | None = None
) -> Any:
    """Decorator for strict mode, that defines a view which requires login, but no permissions.

    A view that is also in a login whitelist doesn't require login, so anyone can access it.
    The middleware tells the view whether it is login whitelisted.

    Also adds the required logic to render the view on the sidebar template.
    """

    admin_pdq_data = {
        "decorator_name": "allow_without_permissions",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": True,
    }

    def decorator(function: Any) -> Any:
        # Save values to view fetch function for middleware handling + potential debugging.
        function.admin_pdq_data = admin_pdq_data

        login_required_function = _login_required(
            function, login_url=login_url, redirect_field_name=redirect_field_name
        )

        # Skip the login check for login whitelisted views.
        if iscoroutinefunction(function):  # ty: ignore[deprecated]

            @wraps(function)
            async def wrap(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
                if getattr(request, "admin_pdq_login_whitelisted", False):
                    return await function(request, *args, **kwargs)
                return await login_required_function(request, *args, **kwargs)

        else:

            @wraps(function)
            def wrap(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
                if getattr(request, "admin_pdq_login_whitelisted", False):
                    return function(request, *args, **kwargs)
                return login_required_function(request, *args, **kwargs)

        return wrap

    return decorator(function) if function else decorator


def permission_required_one(
    permission: Permissions, login_url: str | None = None, raise_exception: bool = False
) -> Callable[[ViewFunc], ViewFunc]:
    """Decorator for views that defines that only one of the indicated permissions are required.

    Also adds the required permissions as a property to that view function.
    The permissions added to the view function can then be used by the sidebar
    template to know whether to render the sidebar menu item that links to that
    view function.
    """

    # Ensure consistent permission format.
    permissions = _sanitize_permissions(permission)

    admin_pdq_data = {
        "decorator_name": "permission_required",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": False,
    }

    def decorator(function: Any) -> Any:

        # Save values to view fetch function for middleware handling +  potential debugging.
        function.admin_pdq_data = admin_pdq_data
        _record_permissions(function, one_of_permissions=permissions)

        async def ahas_one_of_perms(user: _PermissionUser) -> bool:
            for perm in permissions:
                if await user.ahas_perm(perm):
                    return True
            return False

        return _permissions_required(
            function,
            lambda user: any(user.has_perm(perm) for perm in permissions),
            ahas_one_of_perms,
            login_url,
            raise_exception,
        )

    return decorator


def permission_required(
    permission: Permissions, login_url: str | None = None, raise_exception: bool = False
) -> Callable[[ViewFunc], ViewFunc]:
    """Decorator for views that defines a full set of permissions that are required.

    Also adds the required permissions as a property to that view function.
    The permissions added to the view function can then be used by the sidebar
    template to know whether to render the sidebar menu item that links to that
    view function.
    """

    # Ensure consistent permission format.
    permissions = _sanitize_permissions(permission)

    admin_pdq_data = {
        "decorator_name": "permission_required",
        "allow_anonymous_access": False,
        "login_required": True,
        "allow_without_permissions": False,
    }

    def decorator(function: Any) -> Any:

        # Save values to view fetch function for middleware handling + potential debugging.
        function.admin_pdq_data = admin_pdq_data
        _record_permissions(function, full_permissions=permissions)

        return _permissions_required(
            function,
            lambda user: user.has_perms(permissions),
            lambda user: user.ahas_perms(permissions),
            login_url,
            raise_exception,
        )

    return decorator


# Limit imports from this file.
__all__ = [
    "allow_anonymous_access",
    "login_required",
    "allow_without_permissions",
    "permission_required",
    "permission_required_one",
]
