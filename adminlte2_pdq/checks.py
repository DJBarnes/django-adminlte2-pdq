"""System checks for Django AdminLTE2 PDQ. They run with manage.py check, runserver, migrate, and tests."""

# Third-Party Imports.
from django.conf import settings
from django.core.checks import Warning as CheckWarning, register

# Internal Imports.
from adminlte2_pdq.view_access import view_urls


AUTH_MIDDLEWARE = "adminlte2_pdq.middleware.AuthMiddleware"


@register("adminlte2_pdq")
def check_views_define_permissions(app_configs, **kwargs):  # noqa: ARG001
    """adminlte2_pdq.W001: views that require permissions but define none.

    No user can access such a view. The check uses the same rules as AuthMiddleware's warnings
    when such a view is visited, so it only runs when the middleware is installed.
    """
    if AUTH_MIDDLEWARE not in getattr(settings, "MIDDLEWARE", []):
        return []

    from adminlte2_pdq.middleware import AuthMiddleware  # noqa: PLC0415

    middleware = AuthMiddleware(lambda request: None)
    warnings = []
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
