"""Django-AdminLTE2-PDQ Middleware"""

# System Imports.
import logging
from copy import copy
import warnings
from collections.abc import Awaitable, Callable, Iterable
from typing import Literal, TypedDict, cast

# Third-Party Imports.
# asgiref's iscoroutinefunction, as Django 5.2 uses: see the comment in decorators.py.
from asgiref.sync import iscoroutinefunction, markcoroutinefunction, sync_to_async
from django.http import Http404, HttpRequest, HttpResponseRedirect
from django.http.response import HttpResponseBase
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.shortcuts import redirect, resolve_url
from django.urls import ResolverMatch, resolve, is_valid_path
from django.utils.http import escape_leading_slashes
from django.views.generic.base import RedirectView

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings
from adminlte2_pdq.menu import access_sample_available


logger = logging.getLogger(__name__)


class ViewData(TypedDict, total=False):
    """What AuthMiddleware works out about the view of a request, from its URL and its decorator or mixin.

    A name for type checkers only: the view data is a plain dict, and nothing creates or checks a ViewData at run time.
    A URL that doesn't resolve to a view has only the first keys, through full_permissions, and resolver None.
    """

    path: str
    decorator_name: str
    allow_anonymous_access: bool
    login_required: bool
    allow_without_permissions: bool
    one_of_permissions: tuple[str, ...] | None
    full_permissions: tuple[str, ...] | None
    resolver: ResolverMatch | None
    view_class: type | None
    app_name: str
    current_url_name: str | None
    fully_qualified_url_name: str
    view_name: str
    view_type: Literal["class-based", "function-based"]
    view_perm_type: Literal["mixin", "decorator"]


class AuthMiddleware:
    """
    Middleware that requires a user to be authenticated to view any page other
    than ones defined in LOGIN_EXEMPT_ENDPOINTS.
    Exemptions to this requirement can optionally be specified with the
    ADMINLTE2_LOGIN_EXEMPT_WHITELIST setting in your settings.py file.
    (which you can copy from your urls.py).
    If a user tries to access one of these routes, they will be redirected to
    the LOGIN_URL defined in settings.

    Additionally, if the ADMINLTE2_USE_STRICT_POLICY setting is enabled,
    users will be prevented from accessing a route if the view for that route
    does not have permissions or login_required defined on that view.
    If a user tries to access one of these routes, they will be redirected to
    the ADMINLTE2_HOME_ROUTE defined in settings which is the only
    non-login required route that is exempt by default.
    If you would like to add additional exempt routes, you can add them to the
    ADMINLTE2_STRICT_POLICY_WHITELIST setting in your settings.py file.

    Requires authentication middleware and template context processors to be
    loaded. You'll get an error if they aren't.

    Works with sync and async requests. Under ASGI, the checks, which read the user, the session, and the messages, run
    in one sync_to_async call, and the rest of the request, the view included, stays async. Subclasses override the same
    sync methods, such as login_required_hook() and permission_required_hook(), for both. run_auth_checks() is the
    sync path only.
    """

    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponseBase | Awaitable[HttpResponseBase]]) -> None:
        self.get_response = get_response
        # Async when the next handler is, as Django's MiddlewareMixin does.
        self.async_mode = iscoroutinefunction(self.get_response)  # ty: ignore[deprecated]
        if self.async_mode:
            # ty expects a function, not an instance. Django's MiddlewareMixin passes the instance too.
            markcoroutinefunction(self)  # ty: ignore[invalid-argument-type]

    def __call__(self, request: HttpRequest) -> HttpResponseBase | Awaitable[HttpResponseBase]:
        if self.async_mode:
            return self.__acall__(request)
        return self.run_auth_checks(request)

    async def __acall__(self, request: HttpRequest) -> HttpResponseBase:
        """The async path: the same checks as run_auth_checks(), run in a thread, and then the async view."""
        response, view_data = await sync_to_async(self.check_request)(request)
        if response is None:
            # async_mode is True on this path, so the next handler is async.
            response = await cast(Awaitable[HttpResponseBase], self.get_response(request))
            self.record_view_data(response, view_data)
        return response

    def run_auth_checks(self, request: HttpRequest) -> HttpResponseBase:
        """The sync path: check the request, and return the redirect for a user who fails a check, or the view's
        response."""
        response, view_data = self.check_request(request)
        if response is None:
            # async_mode is False on this path, so the next handler is sync.
            response = cast(HttpResponseBase, self.get_response(request))
            self.record_view_data(response, view_data)
        return response

    @staticmethod
    def record_view_data(response: HttpResponseBase, view_data: ViewData) -> None:
        """Attach the view's data to the response of a view with a decorator or mixin, for tests and debugging."""
        if view_data["decorator_name"]:
            response.admin_pdq_data = view_data  # ty: ignore[missing-attribute]

    def check_request(self, request: HttpRequest) -> tuple[HttpResponseBase | None, ViewData]:
        """Various AdminLTE authentication checks upon User trying to access a view.

        Returns (response, view_data). The response is the redirect for a user who fails a check, or None when the
        request goes on to the view. Errors, such as Http404 and PermissionDenied, are raised.
        Redirects are determined by the LOGIN_REDIRECT_URL setting, and the ADMINLTE2_HOME_ROUTE setting.
        """

        # Ensure user object is accessible for Authentication checks and messages is available.
        if not hasattr(request, "user") or not hasattr(request, "session") or not hasattr(request, "_messages"):
            # Django SessionMiddleware is required to use Django AuthenticationMiddleware.
            # Django AuthenticationMiddleware is what gives us access to user object in request.
            # Django MessageMiddleware is required to display messages to user on middleware failure for a view.
            raise ImproperlyConfigured(
                "The Django-AdminLTE2-PDQ AuthMiddleware requires Django authentication middleware to be installed. "
                "Edit your MIDDLEWARE_CLASSES setting to include:\n\n"
                ' * "django.contrib.sessions.middleware.SessionMiddleware",\n'
                ' * "django.contrib.auth.middleware.AuthenticationMiddleware",\n'
                ' * "django.contrib.messages.middleware.MessageMiddleware",\n'
                ' * "adminlte2_pdq.middleware.AuthMiddleware",\n'
                "\nNote that ordering of above middleware DOES matter.\n\n"
                "If the above doesn't solve this error, then ensure your TEMPLATE_CONTEXT_PROCESSORS setting includes"
                ' "django.core.context_processors.auth" as well.'
            )

        # Calculate data for decorated view, in order to determine permission logic.
        view_data = self.parse_request_data(request)

        # An access sample page is only available under the policies its decorator works for. Under the others, handle
        # it as a page that doesn't exist, instead of raising for the decorator.
        if view_data["resolver"] is not None and not access_sample_available(view_data["fully_qualified_url_name"]):
            view_data["resolver"] = None

        # Handle if an invalid url was entered.
        if view_data["resolver"] is None:
            # Verify that the path is not for static, media, favicon, or part of whitelist, in which case a 404 is okay.
            # Everything else should be an actual view. So, a redirect to the home page makes sense.
            if (
                # Is a special route where 404s are okay
                self.is_special_route(view_data)
                # Verify if whitelisted route
                or self.path_starts_with_whitelist_entry(view_data["path"], app_settings.SERVE_404_FUZZY_WHITELIST)
            ):
                raise Http404()

            # Behind a login wall, send anonymous users to the login page, the same as for a page that exists.
            # Otherwise the response would show which urls exist.
            if app_settings.login_required and not self.verify_logged_in(request, view_data):
                return self.redirect_to_login_page(request), view_data

            # Site setup to handle 404s manually.
            if not app_settings.REDIRECT_TO_HOME_ON_404:
                raise Http404()

            # Entered url does not correspond to any view. Redirect to home route.
            # No message when the home page would send the user on to the login page,
            # so the message doesn't show up on the login page.
            show_message = not self.home_requires_login(request)
            if settings.DEBUG:
                # Handle output when DEBUG = True.
                if len(app_settings.RESPONSE_404_DEBUG_MESSAGE) > 0:
                    logger.warning(app_settings.RESPONSE_404_DEBUG_MESSAGE)
                    if show_message:
                        messages.warning(request, app_settings.RESPONSE_404_DEBUG_MESSAGE)
            else:
                # Handle output in production mode (when DEBUG = False).
                if len(app_settings.RESPONSE_404_PRODUCTION_MESSAGE) > 0 and show_message:
                    messages.warning(request, app_settings.RESPONSE_404_PRODUCTION_MESSAGE)

            # Redirect to home route.
            return redirect(app_settings.HOME_ROUTE), view_data

        # Raise errors on conflicting decorator/mixin states.
        # This runs before the login check, so that a misconfigured view fails for every visitor, logged in or not.
        self.check_configuration_errors(view_data)

        # Tell the allow_without_permissions decorator and mixin whether the view is login whitelisted.
        # They require login themselves, unless the view is in a login whitelist.
        # An attribute of the package's own, which HttpRequest doesn't declare.
        request.admin_pdq_login_whitelisted = self.is_login_whitelisted(view_data)  # ty: ignore[invalid-assignment]

        # Handle if view requires user login to proceed.
        # Determined by combination of the ADMINLTE2_USE_LOGIN_REQUIRED and ADMINLTE2_LOGIN_EXEMPT_WHITELIST settings.
        if (app_settings.login_required or view_data["login_required"]) and not self.verify_logged_in(
            request, view_data
        ):
            # User not logged in and view requires login to access.

            # Redirect to login page.
            return self.redirect_to_login_page(request), view_data

        # Warn about decorator/mixin states that work, but probably don't do what was intended.
        # This runs after the login check. A user who is sent to the login page is there because they aren't logged in,
        # and the warnings only make sense once they are. An anonymous user who passes the login check, such as on a
        # login whitelisted view, still gets them.
        self.check_configuration_warnings(request, view_data)

        # Handle if view requires specific user permissions to proceed.
        # Determined by combination of the ADMINLTE2_USE_STRICT_POLICY and ADMINLTE2_STRICT_POLICY_WHITELIST settings.
        permission_required = view_data["decorator_name"] in ("permission_required", "permission_required_one")
        if (app_settings.strict_policy or permission_required) and not self.verify_permissions(request, view_data):
            # An anonymous user can get here when the view doesn't require login, such as a login whitelisted view.
            # They may have the permissions once logged in, so send them to the login page, without a message.
            # AuthenticationMiddleware sets request.user, which HttpRequest doesn't declare.
            if not request.user.is_authenticated:  # ty: ignore[missing-attribute]
                return self.redirect_to_login_page(request), view_data

            # Create potential warnings messages
            if settings.DEBUG:
                # Warning if in development mode.
                warning_message = app_settings.RESPONSE_403_DEBUG_MESSAGE.format(
                    view_type=view_data["view_type"],
                    view_name=view_data["view_name"],
                )
            else:
                # Handle output in production mode (when DEBUG = False).
                warning_message = app_settings.RESPONSE_403_PRODUCTION_MESSAGE

            # Determine if path is 403 fuzzy whitelisted.
            path_is_403_fuzzy_whitelisted = self.path_starts_with_whitelist_entry(
                view_data["path"], app_settings.SERVE_403_FUZZY_WHITELIST
            )
            # If the path should skip 403 checking.
            if path_is_403_fuzzy_whitelisted or not app_settings.REDIRECT_TO_HOME_ON_403:
                # Check if View has a mixin or decorator that will handle checking perms.
                # If not, we should raise PermissionDenied. If it does, we can just skip handling
                # all together as it will be handled at the decorator / mixin level.
                if not permission_required:
                    # Create Django Messages warning.
                    messages.warning(request, warning_message)

                    # No mixin or decorator on view, need to handle here.
                    raise PermissionDenied()  # No mixin or decorator on view, need to handle here.
            else:
                # Create Django Messages warning.
                messages.warning(request, warning_message)

                # Redirect to the Home Route
                return redirect(app_settings.HOME_ROUTE), view_data

        # User passed all tests or wants to handle 403s manually: go on to the view.
        return None, view_data

    def check_configuration_errors(self, view_data: ViewData) -> None:
        """Check for decorator/mixin states that conflict with the policy or the whitelists, and raise
        ImproperlyConfigured upon finding any.

        Runs before the login check, so a misconfigured view fails for every visitor. The states that work, but
        probably not as intended, are warnings instead (see check_configuration_warnings).
        """

        # Check if view is in any whitelists.
        is_login_whitelisted = self.is_login_whitelisted(view_data)
        is_perm_whitelisted = self.is_permission_whitelisted(view_data)

        # Pull out some data from the view_data for easier processing
        view_decorator_name = view_data["decorator_name"]
        view_type = view_data["view_type"]
        view_name = view_data["view_name"]
        view_perm_type = view_data["view_perm_type"]
        decorator_name = self.decorator_display_name(view_data)

        # Handle if using login_required decorator within STRICT mode or Login Required mode.
        if (app_settings.strict_policy or app_settings.login_required) and view_decorator_name == "login_required":
            # Determine some error message values based on mode.
            if app_settings.strict_policy:
                mode_type = "STRICT"
                mode_text = "login and permissions are"
                if view_perm_type == "decorator":
                    related_decorators = "'allow_anonymous_access' or 'allow_without_permissions'"
                else:
                    related_decorators = "'AllowAnonymousAccess' or 'AllowWithoutPermissions'"
                pluralize = "s"
            else:
                mode_type = "LOGIN REQUIRED"
                mode_text = "login is"
                if view_perm_type == "decorator":
                    related_decorators = "'allow_anonymous_access'"
                else:
                    related_decorators = "'AllowAnonymousAccess'"
                pluralize = ""

            # Display error message.
            error_message = (
                f"AdminLtePdq Error: The '{decorator_name}' {view_perm_type} is not supported in AdminLtePdq "
                f"{mode_type} mode. Having {mode_type} mode on implicitly assumes {mode_text} required "
                "for all views that are not in a whitelist setting."
                "\n\n"
                f"Also consider the {related_decorators} {view_perm_type}{pluralize}."
            )
            raise ImproperlyConfigured(error_message)

        # Handle if using allow_anonymous_access or allow_without_permissions decorator in mode that doesn't make sense.
        if (
            # Using allow_anonymous or allow_without_permissions in Loose mode.
            (
                (not app_settings.strict_policy and not app_settings.login_required)
                and view_decorator_name in ["allow_anonymous_access", "allow_without_permissions"]
            )
            # Or using allow_without_permissions outside of strict mode.
            or (not app_settings.strict_policy and view_decorator_name == "allow_without_permissions")
        ):
            # Determine some error message values based on mode.
            if not app_settings.strict_policy and not app_settings.login_required:
                mode_type = "LOOSE"
            else:
                mode_type = "LOGIN REQUIRED"

            # Display error message.
            error_message = (
                f"AdminLtePdq Error: The '{decorator_name}' {view_perm_type} is not supported in AdminLtePdq "
                f"{mode_type} mode. This {view_perm_type} only exists for clarity of permission access in STRICT mode."
            )
            raise ImproperlyConfigured(error_message)

        # Handle if view is strict-mode whitelisted, yet using a decorator that requires permissions.
        if is_perm_whitelisted and view_decorator_name == "permission_required":
            error_message = (
                f"AdminLtePdq Error: The {view_type} view '{view_name}' has a permission {view_perm_type}, "
                "but is in the ADMINLTE2_STRICT_POLICY_WHITELIST setting. Please remove one."
            )
            raise ImproperlyConfigured(error_message)

        # Handle if view is login whitelisted, yet using a decorator that requires login.
        if is_login_whitelisted and view_decorator_name == "login_required":
            error_message = (
                f"AdminLtePdq Error: The {view_type} view '{view_name}' has a '{decorator_name}' "
                f"{view_perm_type}, but is in the ADMINLTE2_LOGIN_EXEMPT_WHITELIST setting. Please remove one."
            )
            raise ImproperlyConfigured(error_message)

    def check_configuration_warnings(self, request: HttpRequest, view_data: ViewData) -> None:
        """Check for decorator/mixin states that work, but probably don't do what was intended, and warn upon finding
        any. In DEBUG mode, each warning is also shown as a message on the page.

        Runs after the login check, so a user who is sent to the login page because they aren't logged in doesn't get
        warnings that only make sense once they are. The states that can't work are errors instead (see
        check_configuration_errors), which run before the login check.
        """

        # Check if view is in any whitelists.
        is_login_whitelisted = self.is_login_whitelisted(view_data)
        is_perm_whitelisted = self.is_permission_whitelisted(view_data)
        view_defines_permissions = bool(view_data["one_of_permissions"]) or bool(view_data["full_permissions"])

        # Pull out some data from the view_data for easier processing
        view_decorator_name = view_data["decorator_name"]
        view_type = view_data["view_type"]
        view_name = view_data["view_name"]
        view_perm_type = view_data["view_perm_type"]
        decorator_name = self.decorator_display_name(view_data)

        # Handle if view is strict-mode whitelisted, and using a decorator that also removes permissions.
        if is_perm_whitelisted and view_decorator_name == "allow_without_permissions":
            self.warn(
                request,
                f"AdminLtePdq Warning: The {view_type} view '{view_name}' has an '{decorator_name}' "
                f"{view_perm_type}, but is also in the ADMINLTE2_STRICT_POLICY_WHITELIST. These two effectively "
                "achieve the same functionality.",
            )

        # Handle if view is login whitelisted but using a decorator/mixin state that doesn't make sense.
        if is_login_whitelisted:
            # Whitelisted, and using a decorator that also removes login. Raise warning.
            if view_decorator_name == "allow_anonymous_access":
                self.warn(
                    request,
                    f"AdminLtePdq Warning: The {view_type} view '{view_name}' has an '{decorator_name}' "
                    f"{view_perm_type}, but is also in the ADMINLTE2_LOGIN_EXEMPT_WHITELIST. These two effectively "
                    "achieve the same functionality.",
                )

            # Handle if whitelists don't make sense.
            # Specifically if view is login whitelisted, but permissions are still required in some way.
            # In such a case, the user still requires login for permissions, so the login whitelist does nothing.

            # Determine if permissions are still required and if they are negated properly.
            requires_permissions = app_settings.strict_policy or view_decorator_name == "permission_required"
            permission_required_not_negated = not (
                is_perm_whitelisted or view_decorator_name == "allow_without_permissions"
            )

            if (
                # It is login whitelisted AND (See above if)
                # Requires permissions via Strict or decorator
                requires_permissions
                # And that permission requirement is not negated somehow
                and permission_required_not_negated
            ):
                if view_perm_type == "decorator":
                    suggested_decorator = "allow_without_permissions"
                else:
                    suggested_decorator = "AllowWithoutPermissions"

                self.warn(
                    request,
                    f"AdminLtePdq Warning: The {view_type} view '{view_name}' is login whitelisted, but the view "
                    "still requires permissions. A user must login to have permissions, so the login whitelist is "
                    "redundant and probably not achieving the desired effect. Correct this by adding the view to "
                    "the permission whitelist setting (ADMINLTE2_STRICT_POLICY_WHITELIST), or by adding the "
                    f"'{suggested_decorator}' {view_perm_type}.",
                )

        # Handle if the view can't be opened by anyone, because it requires permissions but doesn't set any.
        # In production, log the problem for the developers. The request continues, so the user gets the same
        # response as for any other page they can't access: the 403 handling, since no user has the view's
        # (undefined) permissions.
        # A project's permission_required_hook() can open the view for this request.
        if self.strict_view_without_decorator(view_data) and not self.permission_required_hook(request):
            # Strict mode, and the view has no decorator or mixin. Function and class views are treated the same.
            self.warn(request, self.strict_view_without_decorator_message(view_data), production_log=True)
        elif self.permission_view_without_permissions(view_data):
            # The decorator or mixin requires permissions, but doesn't set any.
            self.warn(request, self.missing_permissions_message(view_data), production_log=True)

        # Handle if view is permission exempt view, but has permission requirements defined.
        if (
            # Is permission exempt view.
            view_decorator_name == "allow_without_permissions"
            # But permission values are defined.
            and view_defines_permissions
        ):
            self.warn(
                request,
                f"AdminLtePdq Warning: The {view_type} view '{view_name}' is permission exempt, "
                "but has some permission requirements set. "
                "This means that this view is accessible to anyone authenticated, and the "
                "permissions are ineffective.\n"
                "\n\n"
                "For further information, please see the docs: "
                "https://django-adminlte2-pdq.readthedocs.io/en/latest/authorization/policies.html#strict-policy",
                debug_only=True,
            )

    @staticmethod
    def warn(
        request: HttpRequest, warning_message: str, production_log: bool = False, debug_only: bool = False
    ) -> None:
        """Raise a configuration warning, and show it as a message on the page.

        :param production_log: In production (DEBUG = False), log the warning as an error for the developers instead.
        :param debug_only: Only warn in DEBUG mode.
        """
        if not settings.DEBUG and production_log:
            logger.error(warning_message)
            return
        if not settings.DEBUG and debug_only:
            return

        # Create console warning message.
        warnings.warn(warning_message, RuntimeWarning)
        # Create Django Messages warning.
        messages.warning(request, warning_message)

    @staticmethod
    def decorator_display_name(view_data: ViewData) -> str:
        """The name of the view's decorator, or of its mixin class for a class-based view."""
        if view_data["view_perm_type"] == "decorator":
            return view_data["decorator_name"]
        return view_data["decorator_name"].replace("_", " ").title().replace(" ", "")

    def strict_view_without_decorator(self, view_data: ViewData) -> bool:
        """Determines if, in strict mode, the view has no decorator or mixin, and isn't exempt from permissions.

        No user can pass the permission check for such a view, function or class based, unless a project's
        permission_required_hook() lets the request through. Also used by the adminlte2_pdq.W001 system check.
        """
        return (
            # In strict mode
            app_settings.strict_policy
            # and the view has no decorator or mixin
            and not view_data["decorator_name"]
            # and the view does not have any permissions set
            and not view_data["one_of_permissions"]
            and not view_data["full_permissions"]
            # and not login required
            and not view_data["login_required"]
            # and the view is not exempt from requiring permissions
            and not self.view_is_permission_exempt(view_data)
        )

    @staticmethod
    def strict_view_without_decorator_message(view_data: ViewData) -> str:
        """The explanation for a view without a decorator or mixin in strict mode."""
        view_perm_type = view_data["view_perm_type"]
        return (
            "AdminLtePdq Warning: This project is set to run in strict mode, and "
            f"the {view_data['view_type']} view '{view_data['view_name']}' does not have any {view_perm_type}s set. "
            f"This means that this view is inaccessible until permission {view_perm_type}s "
            "are set for the view, or the view is added to the "
            "ADMINLTE2_STRICT_POLICY_WHITELIST setting."
            "\n\n"
            "For further information, please see the docs: "
            "https://django-adminlte2-pdq.readthedocs.io/en/latest/authorization/policies.html#strict-policy"
        )

    @staticmethod
    def permission_view_without_permissions(view_data: ViewData) -> bool:
        """Determines if the view's decorator or mixin requires permissions, but the view doesn't set any.

        Also used by the adminlte2_pdq.W001 system check.
        """
        view_defines_permissions = bool(view_data["one_of_permissions"]) or bool(view_data["full_permissions"])
        return view_data["decorator_name"] == "permission_required" and not view_defines_permissions

    def missing_permissions_message(self, view_data: ViewData) -> str:
        """The explanation for a view that requires permissions, but does not define any."""
        return (
            f"AdminLtePdq Warning: The {view_data['view_type']} view '{view_data['view_name']}' has permission "
            "requirements, but does not have any permissions set. "
            "This means that this view is inaccessible until permissions "
            "are set for the view.\n"
            "\n\n"
            "For further information, please see the docs: "
            "https://django-adminlte2-pdq.readthedocs.io/en/latest/authorization/policies.html#strict-policy"
        )

    def parse_request_data(self, request: HttpRequest) -> ViewData:
        """Parses request data and generates dict of calculated values."""

        # Handle if the path is missing the trailing slash.
        if self.should_redirect_with_slash(request):
            path = self.get_full_path_with_slash(request)
        else:
            path = request.path_info

        # Try to get the view.
        try:
            resolver = resolve(path)
        except Http404:
            # Request was 404, not valid page.
            data_dict = self.default_view_data(path)
            data_dict["resolver"] = None
            return data_dict

        return self.parse_view_data(path, resolver)

    def default_view_data(self, path: str) -> ViewData:
        """The view data for a view that does not use AdminLtePdq logic."""
        return {
            "path": path,
            "decorator_name": "",
            "allow_anonymous_access": False,
            "login_required": False,
            "allow_without_permissions": False,
            "one_of_permissions": None,
            "full_permissions": None,
        }

    def parse_view_data(self, path: str, resolver: ResolverMatch, update_view: bool = True) -> ViewData:
        """Generates the dict of calculated values for a resolved view.

        When update_view is False, the view's admin_pdq_data attributes are not changed.
        """
        data_dict = self.default_view_data(path)
        data_dict["resolver"] = resolver

        # Determine if view function or view class.
        view_class = getattr(resolver.func, "view_class", None)
        data_dict["view_class"] = view_class

        # Determine universal values.
        app_name = resolver.app_name
        current_url_name = resolver.url_name
        fully_qualified_url_name = f"{app_name}:{current_url_name}"
        data_dict["app_name"] = app_name
        data_dict["current_url_name"] = current_url_name
        data_dict["fully_qualified_url_name"] = fully_qualified_url_name

        # Get extra AdminLtePdq data, if available.
        if view_class:
            # Is class-based view.

            # Get AdminLte class data dict.
            admin_pdq_data = getattr(view_class, "admin_pdq_data", {})
        else:
            # Is function-based view. Get AdminLte function data dict.
            admin_pdq_data = getattr(resolver.func, "admin_pdq_data", {})

        # Process data.
        if view_class:
            # Processing a class-based view.
            # Get class attributes.
            data_dict["view_name"] = view_class.__qualname__
            data_dict["view_type"] = "class-based"
            data_dict["view_perm_type"] = "mixin"

            if admin_pdq_data or app_settings.strict_policy:
                if admin_pdq_data:
                    data_dict["decorator_name"] = admin_pdq_data.get("decorator_name", "")
                    data_dict["allow_anonymous_access"] = admin_pdq_data.get("allow_anonymous_access", False)
                    data_dict["login_required"] = admin_pdq_data.get("login_required", False)
                    data_dict["allow_without_permissions"] = admin_pdq_data.get("allow_without_permissions", False)
                else:
                    # No Mixins used, use default data_dict as admin_pdq_data and also set on view.
                    # NOTE: We only set this default in class-based views.
                    # Function-based will still need a decorator to set the required perms.
                    admin_pdq_data = data_dict
                    if update_view:
                        view_class.admin_pdq_data = data_dict

                # Because we seem unable to get the "updated" class attributes,
                # and only have access to the original literal class-level values,
                # we seem unable to rely on the data dict for this.
                permission_required_one_value = getattr(view_class, "permission_required_one", None)
                permission_required_value = getattr(view_class, "permission_required", None)

                # Sanitize values.
                if permission_required_one_value is not None:
                    # Is populated. Make sure it's the correct format.
                    if isinstance(permission_required_one_value, tuple):
                        # Correct format, pass.
                        pass
                    elif isinstance(permission_required_one_value, list):
                        # Is an iterable type, but not the expected one. Reformat.
                        permission_required_one_value = tuple(permission_required_one_value)
                    else:
                        # Is some other type. Put into a tuple and hope it works out.
                        permission_required_one_value = (permission_required_one_value,)
                if permission_required_value is not None:
                    # Is populated. Make sure it's the correct format.
                    if isinstance(permission_required_value, tuple):
                        # Correct format, pass.
                        pass
                    elif isinstance(permission_required_value, list):
                        # Is an iterable type, but not the expected one. Reformat.
                        permission_required_value = tuple(permission_required_value)
                    else:
                        # Is some other type. Put into a tuple and hope it works out.
                        permission_required_value = (permission_required_value,)

                # Save to data dict.
                data_dict["one_of_permissions"] = permission_required_one_value
                data_dict["full_permissions"] = permission_required_value

                # Update data on the class itself.
                if update_view:
                    view_class.admin_pdq_data["one_of_permissions"] = data_dict["one_of_permissions"]
                    view_class.admin_pdq_data["full_permissions"] = data_dict["full_permissions"]

        else:
            # Processing a function-based view.
            # Get function attributes.
            data_dict["view_name"] = resolver.func.__qualname__
            data_dict["view_type"] = "function-based"
            data_dict["view_perm_type"] = "decorator"

            # Handle for AdminLtePdq-specific attributes.
            if admin_pdq_data:
                data_dict["decorator_name"] = admin_pdq_data.get("decorator_name", "")
                data_dict["allow_anonymous_access"] = admin_pdq_data.get("allow_anonymous_access", False)
                data_dict["login_required"] = admin_pdq_data.get("login_required", False)
                data_dict["allow_without_permissions"] = admin_pdq_data.get("allow_without_permissions", False)

                permission_required_one_value = getattr(resolver.func, "permission_required_one", None)
                permission_required_value = getattr(resolver.func, "permission_required", None)

                data_dict["one_of_permissions"] = permission_required_one_value
                data_dict["full_permissions"] = permission_required_value

        # Return parsed data.
        return data_dict

    def should_redirect_with_slash(self, request: HttpRequest) -> bool:
        """
        Return True if settings.APPEND_SLASH is True and appending a slash to
        the request path turns an invalid path into a valid one.
        """
        if settings.APPEND_SLASH and not request.path_info.endswith("/"):
            urlconf = getattr(request, "urlconf", None)
            current_is_not_valid = not is_valid_path(request.path_info, urlconf)
            appended_slash_is_valid = is_valid_path(f"{request.path_info}/", urlconf)
            if current_is_not_valid and appended_slash_is_valid:
                view = appended_slash_is_valid.func
                return getattr(view, "should_append_slash", True)
        return False

    def get_full_path_with_slash(self, request: HttpRequest) -> str:
        """
        Return the full path of the request with a trailing slash appended.

        Raise a RuntimeError if settings.DEBUG is True and request.method is
        DELETE, POST, PUT, or PATCH.
        """
        new_path = request.get_full_path(force_append_slash=True)
        # Prevent construction of scheme relative urls.
        new_path = escape_leading_slashes(new_path)
        if settings.DEBUG and request.method in ("DELETE", "POST", "PUT", "PATCH"):
            method = request.method
            url = request.get_host() + new_path
            raise RuntimeError(
                f"You called this URL via {method}, but the URL doesn't end "
                "in a slash and you have APPEND_SLASH set. Django can't "
                f"redirect to the slash URL while maintaining {method} data. "
                f"Change your form to point to {url} (note the trailing "
                "slash), or set APPEND_SLASH=False in your Django settings."
            )
        return new_path

    def verify_logged_in(self, request: HttpRequest, view_data: ViewData) -> bool:
        """Checks to verify User is logged in, for views that require it."""

        # If user is already authenticated, just return true.
        # AuthenticationMiddleware sets request.user, which HttpRequest doesn't declare.
        if request.user.is_authenticated:  # ty: ignore[missing-attribute]
            return True

        # User not logged in. Still allow request for the following:
        return (
            # View has allow_anonymous decorator.
            view_data["allow_anonymous_access"] is True
            # If url name exists in whitelist.
            or self.is_login_whitelisted(view_data)
            # If passes requirements for custom login hook (defined on a per-project basis).
            or self.login_required_hook(request)
            # If url is for a special route that does not need processing
            or self.is_special_route(view_data)
        )

    def redirect_to_login_page(self, request: HttpRequest) -> HttpResponseRedirect:
        """Redirect to the login page, with the requested url as "next" unless ADMINLTE2_USE_LOGIN_NEXT is False."""
        redirect_field_name = REDIRECT_FIELD_NAME if app_settings.USE_LOGIN_NEXT else None
        return redirect_to_login(request.get_full_path(), app_settings.login_url, redirect_field_name)

    def home_requires_login(self, request: HttpRequest) -> bool:
        """Determines if the home page would send this user to the login page."""

        # Logged-in users can always reach the home page.
        # AuthenticationMiddleware sets request.user, which HttpRequest doesn't declare.
        if request.user.is_authenticated:  # ty: ignore[missing-attribute]
            return False

        # Check the home page with the same logic as any other request.
        home_request = copy(request)
        home_request.path = home_request.path_info = resolve_url(app_settings.HOME_ROUTE)
        home_data = self.parse_request_data(home_request)
        if home_data["resolver"] is None:
            return False
        return bool(app_settings.login_required or home_data["login_required"]) and not self.verify_logged_in(
            home_request, home_data
        )

    def verify_permissions(self, request: HttpRequest, view_data: ViewData) -> bool:
        """Checks to verify User passes the permission checks, for views that require it."""

        # If user passes perm check, just return true.
        if self.user_passes_perms(request, view_data):
            return True

        # User does not pass perms check. Still allow request for the following:
        return self.view_is_permission_exempt(view_data) or self.permission_required_hook(request)

    def user_passes_perms(self, request: HttpRequest, view_data: ViewData) -> bool:
        """Checks to verify User has required permissions, for views that require it."""
        # AuthenticationMiddleware sets request.user, which HttpRequest doesn't declare.
        user = request.user  # ty: ignore[missing-attribute]

        # Default to failing.
        passed_one_of_perms_check = False
        passed_full_perms_check = False
        # Only allow passing if at least one of the types of perms are set on the view.
        # NOTE: This will help ensure that if the PermissionRequired mixin is used, the user must
        # fill out the `permission_required` attribute for the view to pass perm checks.
        at_least_one_set = False

        if view_data["one_of_permissions"]:
            at_least_one_set = True
            # Partial set exists. Must have at least one of any.
            if any(user.has_perm(perm) for perm in view_data["one_of_permissions"]):
                passed_one_of_perms_check = True
        else:
            # No partial set to pass. Default to true.
            passed_one_of_perms_check = True

        if view_data["full_permissions"]:
            at_least_one_set = True
            # Full set exists. Must have all.
            if all(user.has_perm(perm) for perm in view_data["full_permissions"]):
                passed_full_perms_check = True
        else:
            # No full set to pass. Default to true.
            passed_full_perms_check = True

        # Return true if passes both checks.
        return at_least_one_set and passed_one_of_perms_check and passed_full_perms_check

    def view_is_permission_exempt(self, view_data: ViewData) -> bool:
        """Return whether the view is exempt from requiring permissions in strict mode.

        Leaves out permission_required_hook(), which needs a request. verify_permissions() calls it too.
        """
        return (
            # View has allow_anonymous decorator.
            view_data["allow_anonymous_access"] is True
            # View has allow_anonymous decorator.
            or view_data["allow_without_permissions"] is True
            # If url name exists in whitelist.
            or self.is_permission_whitelisted(view_data)
            # If is the equivalent of the "Django Admin" app.
            or view_data["app_name"] == "admin"
            # If url is for a special route that does not need processing
            or self.is_special_route(view_data)
            # If url is for redirecting.
            or self.verify_redirect_route(view_data["view_class"])
        )

    def is_login_whitelisted(self, view_data: ViewData) -> bool:
        """Determines if view is login-whitelisted. Used for login_required mode or strict mode."""

        # Fetch out path and url names and default to blank string.
        path = view_data.get("path", "")
        url_name = view_data.get("current_url_name", "")
        full_url_name = view_data.get("fully_qualified_url_name", "")

        # In "standard" exemption list.
        # Verify whether each path var is not an empty string and is in the whitelist.
        whitelisted_directly = bool(
            (path and path in app_settings.login_exempt_whitelist)
            or (url_name and url_name in app_settings.login_exempt_whitelist)
            or (full_url_name and full_url_name in app_settings.login_exempt_whitelist)
        )

        # In "project-wide" exemption list.
        # Verify whether path var is not an empty string and is in the fuzzy whitelist.
        whitelisted_fuzzy = self.path_starts_with_whitelist_entry(path, app_settings.LOGIN_EXEMPT_FUZZY_WHITELIST)

        # Return if either whitelisted directly or via fuzzy logic
        return whitelisted_directly or whitelisted_fuzzy

    def is_permission_whitelisted(self, view_data: ViewData) -> bool:
        """Determines if view is permission-whitelisted. Used for strict mode."""

        # Fetch out path and url names and default to blank string.
        path = view_data.get("path", "")
        url_name = view_data.get("current_url_name", "")
        full_url_name = view_data.get("fully_qualified_url_name", "")

        # In "standard" exemption list.
        # Verify whether each path var is not an empty string and is in the whitelist.
        whitelisted_directly = bool(
            (path and path in app_settings.strict_policy_whitelist)
            or (url_name and url_name in app_settings.strict_policy_whitelist)
            or (full_url_name and full_url_name in app_settings.strict_policy_whitelist)
        )

        # In "project-wide" exemption list.
        # Verify whether path var is not an empty string and is in the fuzzy whitelist.
        whitelisted_fuzzy = self.path_starts_with_whitelist_entry(path, app_settings.STRICT_POLICY_FUZZY_WHITELIST)

        # Return if either whitelisted directly or via fuzzy logic
        return whitelisted_directly or whitelisted_fuzzy

    def path_starts_with_whitelist_entry(self, path: str, whitelist: Iterable[str]) -> bool:
        """Determine if a path starts with an entry in a given whitelist"""
        whitelisted = False
        for entry in whitelist:
            if path and path.startswith(entry):
                whitelisted = True
        return whitelisted

    def login_required_hook(self, request: HttpRequest) -> bool:
        """Hook that can be overridden in subclasses to add additional ways
        to pass the login required criteria. Should return either True or False."""
        return False

    def permission_required_hook(self, request: HttpRequest) -> bool:
        """Hook that can be overridden in subclasses to add additional ways
        to pass the login required criteria. Should return either True or False."""
        return False

    def is_special_route(self, view_data: ViewData) -> bool:
        """Check if the path is a special route that should forego checks"""

        path = view_data["path"]

        return (
            # If url is for favicon
            self.verify_favicon_route(path)
            # If url is for static, as defined in settings.
            or self.verify_static_route(path)
            # If url is for media, as defined in settings.
            or self.verify_media_route(path)
            # If url is for websockets, as defined in settings.
            or self.verify_websocket_route(path)
        )

    def verify_favicon_route(self, path: str) -> bool:
        """Verify that the path of the request is not a favicon request."""
        return path == "/favicon.ico"

    def verify_static_route(self, path: str) -> bool:
        """Verify that the path of the request is not a STATIC URL"""
        return_val = False
        if app_settings.static_url and app_settings.static_url != "/":
            return_val = path.startswith(app_settings.static_url)
        return return_val

    def verify_media_route(self, path: str) -> bool:
        """Verify that the path of the request is not a MEDIA URL"""
        return_val = False
        if app_settings.media_url and app_settings.media_url != "/":
            return_val = path.startswith(app_settings.media_url)
        return return_val

    def verify_websocket_route(self, path: str) -> bool:
        """Verify that the path of the request is not a WEBSOCKET URL"""
        return_val = False
        if app_settings.WEBSOCKET_URL and app_settings.WEBSOCKET_URL != "/":
            return_val = path.startswith(app_settings.WEBSOCKET_URL)
        return return_val

    def verify_redirect_route(self, view_class: type | None) -> bool:
        """Verify that the view class is a RedirectView"""
        return view_class is not None and view_class == RedirectView
