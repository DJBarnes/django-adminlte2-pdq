"""System checks for Django AdminLTE2 PDQ. They run with manage.py check, runserver, migrate, and tests."""

# System Imports.
from collections.abc import Sequence
from typing import Any

# Third-Party Imports.
from django.apps import AppConfig
from django.conf import settings
from django.http import HttpResponse
from django.core.checks import CheckMessage, Warning as CheckWarning, register

# Internal Imports.
from adminlte2_pdq.view_access import view_urls


AUTH_MIDDLEWARE = "adminlte2_pdq.middleware.AuthMiddleware"

# Setting names that 0.5.0 removed, and the settings that replace them. The package no longer reads them.
REMOVED_SETTINGS = {
    # Deprecated in 0.3.0.
    "LOGOUT_URL": "ADMINLTE2_LOGOUT_URL",
    "PWD_RESET_ROUTE": "ADMINLTE2_PASSWORD_RESET_ROUTE",
    "PWD_RESET_DONE_ROUTE": "ADMINLTE2_PASSWORD_RESET_DONE_ROUTE",
    "PWD_RESET_CONFIRM_ROUTE": "ADMINLTE2_PASSWORD_RESET_CONFIRM_ROUTE",
    "PWD_RESET_COMPLETE_ROUTE": "ADMINLTE2_PASSWORD_RESET_COMPLETE_ROUTE",
    "REGISTER_ROUTE": "ADMINLTE2_REGISTER_ROUTE",
    "PWD_CHANGE": "ADMINLTE2_PASSWORD_CHANGE_ROUTE",
    "PWD_CHANGE_DONE": "ADMINLTE2_PASSWORD_CHANGE_DONE_ROUTE",
    "WEBSOCKET_URL": "ADMINLTE2_WEBSOCKET_URL",
    # Deprecated in 0.4.0.
    "ADMINLTE2_STRICT_POLICY_SERVE_403_FUZZY_WHITELIST": "ADMINLTE2_SERVE_403_FUZZY_WHITELIST",
    "ADMINLTE2_STRICT_POLICY_SERVE_404_FUZZY_WHITELIST": "ADMINLTE2_SERVE_404_FUZZY_WHITELIST",
}


@register("adminlte2_pdq")
def check_views_define_permissions(app_configs: Sequence[AppConfig] | None, **kwargs: Any) -> list[CheckMessage]:  # noqa: ARG001
    """adminlte2_pdq.W001: views that require permissions but define none.

    No user can access such a view. The check uses the same rules as AuthMiddleware's warnings
    when such a view is visited, so it only runs when the middleware is installed.
    """
    if AUTH_MIDDLEWARE not in getattr(settings, "MIDDLEWARE", []):
        return []

    from adminlte2_pdq.middleware import AuthMiddleware  # noqa: PLC0415

    # Only the middleware's checks are used here. It never calls the view, so the response doesn't matter.
    middleware = AuthMiddleware(lambda request: HttpResponse())
    warnings: list[CheckMessage] = []
    for url in view_urls():
        path, match = url.path, url.match
        view_data = middleware.parse_view_data(path, match, update_view=False)
        # There is no request at startup. The base AuthMiddleware's permission_required_hook() doesn't use it,
        # and the check only runs with the base AuthMiddleware, not with a project's subclass.
        no_user_can_access = middleware.strict_view_without_decorator(None, view_data)
        no_user_can_access = no_user_can_access or middleware.permission_view_without_permissions(view_data)
        if no_user_can_access:
            warnings.append(
                CheckWarning(
                    f"The {view_data['view_type']} view '{view_data['view_name']}' ({path}) requires "
                    "permissions, but does not have any set. No user can access it.",
                    hint=(
                        "Set the view's permissions, or mark it with allow_without_permissions "
                        "(AllowWithoutPermissionsMixin for class-based views), or add it to "
                        "ADMINLTE2_STRICT_POLICY_WHITELIST."
                    ),
                    obj=view_data["view_class"] or match.func,
                    id="adminlte2_pdq.W001",
                )
            )
    return warnings


@register("adminlte2_pdq")
def check_removed_settings(app_configs: Sequence[AppConfig] | None, **kwargs: Any) -> list[CheckMessage]:  # noqa: ARG001
    """adminlte2_pdq.W002: settings the project sets under a name that 0.5.0 removed.

    The package no longer reads them, so the project gets the new setting's value (or its default) instead.
    """
    return [
        CheckWarning(
            f"The {old_name} setting was removed in django-adminlte2-pdq 0.5.0, and is no longer read.",
            hint=(
                f"Rename it to {new_name}. If the project uses {old_name} for something else, add "
                "adminlte2_pdq.W002 to SILENCED_SYSTEM_CHECKS."
            ),
            id="adminlte2_pdq.W002",
        )
        for old_name, new_name in REMOVED_SETTINGS.items()
        if hasattr(settings, old_name)
    ]
