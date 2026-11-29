"""Deprecated: the package's settings, as module constants. Use adminlte2_pdq.app_settings instead.

The package reads its settings through app_settings, each time they are used, so that override_settings works. These
names still work, with a DeprecationWarning, and return the current value. They will be removed in a future release.
"""

# System Imports.
import warnings

# Internal Imports.
from adminlte2_pdq import app_settings as _app_settings


# Each old constant, and the app_settings attribute it reads.
_REPLACEMENTS = {
    "DATETIME_WIDGET": "DATETIME_WIDGET",
    "DATE_WIDGET": "DATE_WIDGET",
    "TIME_WIDGET": "TIME_WIDGET",
    "BOLD_REQUIRED_FIELDS": "BOLD_REQUIRED_FIELDS",
    "ASTERISK_REQUIRED_FIELDS": "ASTERISK_REQUIRED_FIELDS",
    "REDIRECT_TO_HOME_ON_403": "REDIRECT_TO_HOME_ON_403",
    "REDIRECT_TO_HOME_ON_404": "REDIRECT_TO_HOME_ON_404",
    "RESPONSE_403_DEBUG_MESSAGE": "RESPONSE_403_DEBUG_MESSAGE",
    "RESPONSE_403_PRODUCTION_MESSAGE": "RESPONSE_403_PRODUCTION_MESSAGE",
    "RESPONSE_404_DEBUG_MESSAGE": "RESPONSE_404_DEBUG_MESSAGE",
    "RESPONSE_404_PRODUCTION_MESSAGE": "RESPONSE_404_PRODUCTION_MESSAGE",
    "DEMO_CSS_COLORS": "DEMO_CSS_COLORS",
    "LOGIN_URL": "login_url",
    "LOGOUT_URL": "LOGOUT_URL",
    "PWD_RESET_ROUTE": "PASSWORD_RESET_ROUTE",
    "PWD_RESET_DONE_ROUTE": "PASSWORD_RESET_DONE_ROUTE",
    "PWD_RESET_CONFIRM_ROUTE": "PASSWORD_RESET_CONFIRM_ROUTE",
    "PWD_RESET_COMPLETE_ROUTE": "PASSWORD_RESET_COMPLETE_ROUTE",
    "REGISTER_ROUTE": "REGISTER_ROUTE",
    "MEDIA_ROUTE": "media_url",
    "STATIC_ROUTE": "static_url",
    "WEBSOCKET_ROUTE": "WEBSOCKET_URL",
    "USE_LOGIN_NEXT": "USE_LOGIN_NEXT",
    "HOME_ROUTE": "HOME_ROUTE",
    "PWD_CHANGE": "PASSWORD_CHANGE_ROUTE",
    "PWD_CHANGE_DONE": "PASSWORD_CHANGE_DONE_ROUTE",
    "LOGIN_EXEMPT_WHITELIST": "login_exempt_whitelist",
    "STRICT_POLICY_WHITELIST": "strict_policy_whitelist",
    "LOGIN_EXEMPT_FUZZY_WHITELIST": "LOGIN_EXEMPT_FUZZY_WHITELIST",
    "STRICT_POLICY_FUZZY_WHITELIST": "STRICT_POLICY_FUZZY_WHITELIST",
    "LOGIN_REQUIRED": "login_required",
    "STRICT_POLICY": "strict_policy",
    "STRICT_POLICY_SERVE_403_FUZZY_WHITELIST": "STRICT_POLICY_SERVE_403_FUZZY_WHITELIST",
    "STRICT_POLICY_SERVE_404_FUZZY_WHITELIST": "STRICT_POLICY_SERVE_404_FUZZY_WHITELIST",
}


def __getattr__(name):
    """Return an old constant's current value, with a DeprecationWarning."""
    if name == "PACKAGE_PAGE_ROUTES":
        replacement = "adminlte2_pdq.app_settings.PACKAGE_PAGE_ROUTES"
        value = _app_settings.PACKAGE_PAGE_ROUTES
    elif name in _REPLACEMENTS:
        replacement = f"adminlte2_pdq.app_settings.app_settings.{_REPLACEMENTS[name]}"
        value = getattr(_app_settings.app_settings, _REPLACEMENTS[name])
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    warnings.warn(
        f"adminlte2_pdq.constants.{name} is deprecated and will be removed in a future release. "
        f"Use {replacement} instead, which reads the current setting.",
        DeprecationWarning,
        stacklevel=2,
    )
    return value
