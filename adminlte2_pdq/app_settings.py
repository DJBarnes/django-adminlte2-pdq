"""
Settings for Django-AdminLTE2-PDQ, read from the project's Django settings.

Use them as attributes of app_settings, such as app_settings.HOME_ROUTE. Each UPPERCASE attribute is the Django
setting of the same name with the ``ADMINLTE2_`` prefix, such as ADMINLTE2_HOME_ROUTE, or its default if the project
doesn't set it. The lowercase attributes are values worked out from settings, such as strict_policy and the full
whitelists, which add the package's own routes to the project's.

Settings are read when they are used, not once on import. So override_settings works for them, in this package's
tests and in a project's own tests. And as attributes, instead of setting names in strings, a misspelled setting is
an AttributeError.

Values are cached until a setting changes: Django's setting_changed signal, which override_settings sends, clears the
cache. Settings don't change while a project runs, so in production each value is read once.

Every setting is documented in docs/source/configuration/ (tested in core/settings/test_app_settings.py).
"""

# System Imports.
import copy
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Generic, Self, TypeVar, overload

# Third-Party Imports.
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.signals import setting_changed
from django.urls import reverse_lazy
from django.utils.safestring import mark_safe

# Internal Imports.
from adminlte2_pdq import generate_color_css as _color_css

# menu imports app_settings, so MenuNode is imported for type checkers only.
if TYPE_CHECKING:
    from adminlte2_pdq.menu import MenuNode


SETTING_PREFIX = "ADMINLTE2_"

# Tells a setting the project doesn't set from one set to None.
_NOT_SET = object()

# The values read from settings, by name, until a setting changes.
_cache: dict[str, Any] = {}

# A setting's value, after its convert function.
T = TypeVar("T")


def _clear_cache(**kwargs: Any) -> None:  # noqa: ARG001
    """Clear the cached values when a setting changes, such as with override_settings."""
    _cache.clear()


setting_changed.connect(_clear_cache)


def _copy(value: T) -> T:
    """A copy of a list, dict, or set, so that changing it doesn't change the cached value. Others as they are."""
    return copy.copy(value) if isinstance(value, (list, dict, set)) else value


# The package's own pages that every logged-in user can open in every policy mode, like the home page.
# A decorator can't do this: each one is an error in at least one mode, so these pages use the whitelist.
PACKAGE_PAGE_ROUTES = [
    "adminlte2_pdq:sample_form",
    "adminlte2_pdq:sample1",
    "adminlte2_pdq:sample2",
    "adminlte2_pdq:demo-css",
    "adminlte2_pdq:demo-css-alerts",
    "adminlte2_pdq:demo-css-boxes-solid",
    "adminlte2_pdq:demo-css-boxes-standard",
    "adminlte2_pdq:demo-css-buttons-basic",
    "adminlte2_pdq:demo-css-buttons-specialized",
    "adminlte2_pdq:demo-css-carousels",
    "adminlte2_pdq:demo-css-forms",
    "adminlte2_pdq:demo-css-full-span-links",
    "adminlte2_pdq:demo-css-labels",
    "adminlte2_pdq:demo-css-modals",
    "adminlte2_pdq:demo-css-tables",
    "adminlte2_pdq:demo-css-typography",
    "adminlte2_pdq:demo-css-ui-general",
    "adminlte2_pdq:demo-css-widgets",
]

# The colors on the demo CSS pages, unless the project sets ADMINLTE2_DEMO_CSS_COLORS.
DEFAULT_DEMO_CSS_COLORS = {
    name: _color_css.COLORS_BY_NAME[name].base
    for name in (
        "default",
        "primary",
        "info",
        "success",
        "warning",
        "danger",
        "navy",
        "blue",
        "teal",
        "olive",
        "lime",
        "orange",
        "fuchsia",
        "indigo",
        "purple",
        "maroon",
        "gray",
        "black",
    )
}

DEFAULT_RESPONSE_403_DEBUG_MESSAGE = (
    "AdminLtePdq Warning: Attempted to access {view_type} view '{view_name}' which "
    "requires permissions, and user permission requirements were not met. "
    "Redirected to project home instead. \n"
    "\n\n"
    "For further information, please see the docs: "
    "https://django-adminlte2-pdq.readthedocs.io/"
)
DEFAULT_NOT_FOUND_MESSAGE = (
    "Unable to locate the requested page. If you believe this was an error, please contact the site administrator."
)


class Setting(Generic[T]):
    """
    A setting, read from the Django setting of the same name with the ``ADMINLTE2_`` prefix.

    A descriptor: as a class attribute of AppSettings, it reads the Django setting each time the attribute is used.
    Its type is the value's type: the default's, or what convert returns.

    :param default: The value when the project doesn't set it.
    :param convert: A function applied to the value, such as tuple for a list of path prefixes.
    """

    # Set by __set_name__, when AppSettings is created.
    name: str
    setting_name: str

    @overload
    def __init__(self, default: T, convert: None = None) -> None: ...
    @overload
    def __init__(self, default: object, convert: Callable[[Any], T]) -> None: ...
    def __init__(self, default: object, convert: Callable[[Any], Any] | None = None) -> None:
        self.default = default
        self.convert = convert

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name
        self.setting_name = SETTING_PREFIX + name

    @overload
    def __get__(self, instance: None, owner: type) -> Self: ...
    @overload
    def __get__(self, instance: object, owner: type) -> T: ...
    def __get__(self, instance: object, owner: type) -> Any:
        if instance is None:
            return self
        if self.setting_name not in _cache:
            _cache[self.setting_name] = self.read()
        return _copy(_cache[self.setting_name])

    def read(self) -> Any:
        """Read the setting from the Django settings."""
        value = getattr(settings, self.setting_name, _NOT_SET)
        if value is _NOT_SET:
            # A copy of a default list or dict, so that changing it doesn't change the default. Others as they are:
            # copying a lazy default, such as reverse_lazy(), is slow.
            value = _copy(self.default)
        return self.convert(value) if self.convert else value


def _consistent_color_parts(value: object) -> tuple[str, ...]:
    """ADMINLTE2_CONSISTENT_COLORS, as the parts to load, in their load order. True is every part, False none."""
    parts = _color_css.CONSISTENT_COLOR_PARTS
    if isinstance(value, bool) or value is None:
        return parts if value else ()
    if isinstance(value, str) or not isinstance(value, (list, tuple, set, frozenset)):
        raise ImproperlyConfigured(
            f"ADMINLTE2_CONSISTENT_COLORS must be True, False, or a list of parts from {list(parts)}. Got {value!r}."
        )
    unknown = sorted(str(part) for part in value if part not in parts)
    if unknown:
        raise ImproperlyConfigured(
            f"ADMINLTE2_CONSISTENT_COLORS has unknown parts {unknown}. The parts are {list(parts)}."
        )
    return tuple(part for part in parts if part in value)


def _message(value: object) -> str:
    """A message setting, as a string without surrounding whitespace."""
    return str(value).strip()


class AppSettings:
    """Django-AdminLTE2-PDQ settings, with their defaults. See the module docstring."""

    # Policies (see docs/source/configuration/authorization.rst).
    USE_LOGIN_REQUIRED = Setting(False)
    USE_STRICT_POLICY = Setting(False)
    # The project's own whitelist entries. The full whitelists, with the package's routes, are login_exempt_whitelist
    # and strict_policy_whitelist below.
    LOGIN_EXEMPT_WHITELIST: Setting[list[str]] = Setting([], list)
    STRICT_POLICY_WHITELIST: Setting[list[str]] = Setting([], list)
    LOGIN_EXEMPT_FUZZY_WHITELIST: Setting[tuple[str, ...]] = Setting([], tuple)
    STRICT_POLICY_FUZZY_WHITELIST: Setting[tuple[str, ...]] = Setting([], tuple)
    USE_LOGIN_NEXT = Setting(True)

    # 403 and 404 handling.
    REDIRECT_TO_HOME_ON_403 = Setting(True)
    REDIRECT_TO_HOME_ON_404 = Setting(True)
    # Under every policy, despite the old names.
    SERVE_403_FUZZY_WHITELIST: Setting[tuple[str, ...]] = Setting([], tuple)
    SERVE_404_FUZZY_WHITELIST: Setting[tuple[str, ...]] = Setting([], tuple)
    RESPONSE_403_DEBUG_MESSAGE = Setting(DEFAULT_RESPONSE_403_DEBUG_MESSAGE, _message)
    RESPONSE_403_PRODUCTION_MESSAGE = Setting(DEFAULT_NOT_FOUND_MESSAGE, _message)
    RESPONSE_404_DEBUG_MESSAGE = Setting("AdminLtePdq Warning: The page you were looking for does not exist.", _message)
    RESPONSE_404_PRODUCTION_MESSAGE = Setting(DEFAULT_NOT_FOUND_MESSAGE, _message)

    # Known routes (see docs/source/configuration/known_routes.rst).
    HOME_ROUTE = Setting("adminlte2_pdq:home")
    LOGOUT_URL: Setting[str] = Setting(reverse_lazy("logout"))
    PASSWORD_RESET_ROUTE = Setting("password_reset")
    PASSWORD_RESET_DONE_ROUTE = Setting("password_reset_done")
    PASSWORD_RESET_CONFIRM_ROUTE = Setting("password_reset_confirm")
    PASSWORD_RESET_COMPLETE_ROUTE = Setting("password_reset_complete")
    REGISTER_ROUTE = Setting("adminlte2_pdq:register")
    PASSWORD_CHANGE_ROUTE = Setting("password_change")
    PASSWORD_CHANGE_DONE_ROUTE = Setting("password_change_done")
    WEBSOCKET_URL = Setting("/ws/")

    # Look (see docs/source/configuration/home.rst and front_end_styling.rst).
    LOGO_TEXT: Setting[str] = Setting(mark_safe("<b>Admin</b>LTE"))
    LOGO_TEXT_SMALL: Setting[str] = Setting(mark_safe("<b>A</b>LTE"))
    VERSION = Setting("")
    SKIN_CLASS = Setting("skin-blue")
    # None: worked out from SKIN_CLASS (see the get_skin_class_light and get_skin_class_dark template tags).
    SKIN_CLASS_LIGHT: Setting[str | None] = Setting(None)
    SKIN_CLASS_DARK: Setting[str | None] = Setting(None)
    SKIN_FOLLOW_BROWSER = Setting(True, bool)
    # The parts to load, in order (see _consistent_color_parts). An empty tuple when off.
    CONSISTENT_COLORS = Setting(False, _consistent_color_parts)
    DEMO_CSS_COLORS: Setting[dict[str, Any]] = Setting(DEFAULT_DEMO_CSS_COLORS, dict)
    # Whether messages of the same level show in one alert (see the get_message_items template tag).
    GROUP_MESSAGES = Setting(False, bool)

    # Menu (see docs/source/configuration/menu.rst). MENU None: the package's default menu, when its routes are
    # registered (see the sidebar_menu template tags).
    MENU: "Setting[list[MenuNode] | None]" = Setting(None)
    INCLUDE_MAIN_NAV_ON_ADMIN_PAGES = Setting(False)
    INCLUDE_ADMIN_NAV_ON_MAIN_PAGES = Setting(False)
    USE_MENU_GROUP_SEPARATOR = Setting(True)

    # Django admin (see docs/source/configuration/admin.rst).
    INCLUDE_ADMIN_HOME_LINK = Setting(False)
    ADMIN_INDEX_USE_APP_LIST = Setting(False)
    ADMIN_MENU_IN_TREE = Setting(False)
    ADMIN_CONTROL_SIDEBAR_TABS: Setting[dict[str, bool]] = Setting({}, dict)

    # Forms (see docs/source/configuration/form.rst).
    DATETIME_WIDGET = Setting("native")
    DATE_WIDGET = Setting("native")
    TIME_WIDGET = Setting("native")
    BOLD_REQUIRED_FIELDS = Setting(True)
    ASTERISK_REQUIRED_FIELDS = Setting(True)

    # region Values worked out from settings

    def check_policy(self) -> tuple[bool, bool]:
        """Raise ImproperlyConfigured for a whitelist used without its policy.

        Runs at startup (see apps.py), and each time strict_policy or login_required is read. A valid result is
        cached until a setting changes; an invalid one raises each time.
        """
        if "check_policy" in _cache:
            return _cache["check_policy"]
        strict_policy = bool(self.USE_STRICT_POLICY)
        login_required = strict_policy or bool(self.USE_LOGIN_REQUIRED)
        for name in ("STRICT_POLICY_WHITELIST", "STRICT_POLICY_FUZZY_WHITELIST"):
            if not strict_policy and getattr(settings, SETTING_PREFIX + name, None):
                raise ImproperlyConfigured(f"Can't use {SETTING_PREFIX + name} outside of STRICT_POLICY = True.")
        for name in ("LOGIN_EXEMPT_WHITELIST", "LOGIN_EXEMPT_FUZZY_WHITELIST"):
            if not login_required and getattr(settings, SETTING_PREFIX + name, None):
                raise ImproperlyConfigured(f"Can't use {SETTING_PREFIX + name} outside of LOGIN_REQUIRED = True.")
        _cache["check_policy"] = (strict_policy, login_required)
        return strict_policy, login_required

    @property
    def strict_policy(self) -> bool:
        """Whether the strict policy is on."""
        return self.check_policy()[0]

    @property
    def login_required(self) -> bool:
        """Whether login is required: the login required policy, or the strict policy, which implies it."""
        return self.check_policy()[1]

    @property
    def login_url(self) -> str:
        """Django's LOGIN_URL setting."""
        return settings.LOGIN_URL

    @property
    def media_url(self) -> str:
        """Django's MEDIA_URL setting."""
        return settings.MEDIA_URL

    @property
    def static_url(self) -> str:
        """Django's STATIC_URL setting."""
        return settings.STATIC_URL

    @property
    def login_exempt_whitelist(self) -> list[str]:
        """The routes that don't require login: the package's login, logout, password reset, and register routes,
        and the project's ADMINLTE2_LOGIN_EXEMPT_WHITELIST."""
        if "login_exempt_whitelist" not in _cache:
            _cache["login_exempt_whitelist"] = self._package_login_exempt_routes() + self.LOGIN_EXEMPT_WHITELIST
        return list(_cache["login_exempt_whitelist"])

    @property
    def strict_policy_whitelist(self) -> list[str]:
        """The routes that don't require permissions: the home and password change routes, the package's pages, the
        package's login exempt routes, and the project's ADMINLTE2_STRICT_POLICY_WHITELIST.

        The project's login exempt routes aren't included: a route in ADMINLTE2_LOGIN_EXEMPT_WHITELIST still needs
        permissions under the strict policy, unless it is in ADMINLTE2_STRICT_POLICY_WHITELIST too.
        """
        if "strict_policy_whitelist" not in _cache:
            _cache["strict_policy_whitelist"] = (
                [self.HOME_ROUTE, self.PASSWORD_CHANGE_ROUTE, self.PASSWORD_CHANGE_DONE_ROUTE, *PACKAGE_PAGE_ROUTES]
                + self._package_login_exempt_routes()
                + self.STRICT_POLICY_WHITELIST
            )
        return list(_cache["strict_policy_whitelist"])

    def _package_login_exempt_routes(self) -> list[str]:
        """The package's own routes that never require login."""
        return [
            self.login_url,
            self.LOGOUT_URL,
            self.PASSWORD_RESET_ROUTE,
            self.PASSWORD_RESET_DONE_ROUTE,
            self.PASSWORD_RESET_CONFIRM_ROUTE,
            self.PASSWORD_RESET_COMPLETE_ROUTE,
            self.REGISTER_ROUTE,
        ]

    # endregion Values worked out from settings


app_settings = AppSettings()
