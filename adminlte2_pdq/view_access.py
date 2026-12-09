"""Who can open each view of the project, under the current settings.

The showviews management command lists the views by these results, and the adminlte2_pdq.W001 system check and the
showroutes command use the same walk through the URL configuration. The decisions come from AuthMiddleware's own
methods, so they match what happens when the view is requested.
"""

# System Imports.
from collections.abc import Callable, Iterable, Iterator
from typing import TYPE_CHECKING, Any, NamedTuple

# Third-Party Imports.
from django.conf import settings
from django.http import HttpResponse
from django.contrib.admin import AdminSite
from django.contrib.admin.options import BaseModelAdmin
from django.core.exceptions import ImproperlyConfigured
from django.urls import URLPattern, URLResolver, get_resolver
from django.urls.resolvers import ResolverMatch
from django.utils.module_loading import import_string

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings
from adminlte2_pdq.menu import access_sample_available

if TYPE_CHECKING:
    # Imported in the functions at run time, as the comments there say.
    from adminlte2_pdq.middleware import AuthMiddleware


# Who can open a view, from the most open to the least. The headings are the showviews section headings.
ANYONE = "anyone"
LOGIN = "login"
PERMISSIONS = "permissions"
NO_ONE = "no-one"
ERRORS = "errors"
UNAVAILABLE = "unavailable"
ACCESS_HEADINGS = {
    ANYONE: "Anyone",
    LOGIN: "Login Required",
    PERMISSIONS: "Permissions Required",
    NO_ONE: "No One",
    ERRORS: "Configuration Errors",
    UNAVAILABLE: "Not Available Under This Policy",
}


class ViewURL(NamedTuple):
    """A view's URL: its path, its route without the leading slash, how Django resolves it, and its URL pattern.

    The path and the route are built from the route text, so routes with converters keep them as text, for example
    "/books/<int:pk>/".
    """

    path: str
    route: str
    match: ResolverMatch
    pattern: URLPattern


class ViewAccess(NamedTuple):
    """Who can open a view (one of the access values above), why, and the permissions it requires, if any."""

    url: ViewURL
    access: str
    reasons: list[str]
    permissions: str


def _route_text(pattern: object) -> str:
    """The text of a URL pattern's route, without regex anchors."""
    route = str(pattern)
    if route.startswith("^"):
        route = route[1:]
    if route.endswith("$"):
        route = route[:-1]
    return route


def view_urls(
    patterns: Iterable[object] | None = None,
    prefix: str = "",
    app_names: tuple[str, ...] = (),
    namespaces: tuple[str, ...] = (),
) -> Iterator[ViewURL]:
    """Yield a ViewURL for every view in a URL configuration, the project's by default.

    Entries that are neither a URL pattern nor an include() are skipped.
    """
    if patterns is None:
        patterns = get_resolver().url_patterns
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            route = prefix + _route_text(pattern.pattern)
            yield from view_urls(
                pattern.url_patterns,
                route,
                app_names + ((pattern.app_name,) if pattern.app_name else ()),
                namespaces + ((pattern.namespace,) if pattern.namespace else ()),
            )
        elif isinstance(pattern, URLPattern):
            route = prefix + _route_text(pattern.pattern)
            match = ResolverMatch(
                pattern.callback,
                (),
                {},
                url_name=pattern.name,
                app_names=list(app_names),
                namespaces=list(namespaces),
                route=route,
            )
            yield ViewURL(f"/{route}", route, match, pattern)


def _whitelist_reasons(
    middleware: "AuthMiddleware",
    view_data: dict[str, Any],
    kind: str,
    project_whitelist: Iterable[str],
    full_whitelist: Iterable[str],
    fuzzy_whitelist: Iterable[str],
) -> list[str]:
    """The whitelists the view is in, as AuthMiddleware matches them: the project's own entries, the package's own
    routes (which the package adds to the project's whitelist), and the fuzzy whitelist of path prefixes."""
    names = (view_data["path"], view_data["current_url_name"], view_data["fully_qualified_url_name"])
    reasons = []
    if any(name and name in project_whitelist for name in names):
        reasons.append(f"{kind} whitelist")
    elif any(name and name in full_whitelist for name in names):
        reasons.append(f"package {kind} whitelist")
    if middleware.path_starts_with_whitelist_entry(view_data["path"], fuzzy_whitelist):
        reasons.append(f"{kind} fuzzy whitelist")
    return reasons


def _reasons(
    middleware: "AuthMiddleware",
    view_data: dict[str, Any],
    admin_staff_login: bool,
    django_login_check: bool,
    all_whitelists: bool = False,
) -> list[str]:
    """Why the view gets its access: its decorator or mixin, the admin's staff login or Django's own login check, the
    policy, the whitelists, and the routes that AuthMiddleware lets through without checks.

    A whitelist is only listed where it changes the access: the login whitelist when the policy or the view requires
    login, and the strict whitelist under the strict policy. With all_whitelists, every whitelist the view is in is
    listed, for configuration errors, which a whitelist can cause under any policy.
    """
    reasons = []
    decorator_name = view_data["decorator_name"]
    if decorator_name == "permission_required" and view_data["view_perm_type"] == "decorator":
        # Both permission decorators record "permission_required". The permissions tell them apart.
        if view_data["one_of_permissions"]:
            reasons.append("permission_required_one decorator")
        if view_data["full_permissions"] or not view_data["one_of_permissions"]:
            reasons.append("permission_required decorator")
    elif decorator_name:
        name = middleware.decorator_display_name(view_data)
        reasons.append(f"{name} decorator" if view_data["view_perm_type"] == "decorator" else f"{name}Mixin")
    elif admin_staff_login:
        reasons.append("Django admin staff login")
    elif django_login_check:
        reasons.append("Django's own access check")

    if not decorator_name:
        if app_settings.strict_policy:
            reasons.append("strict policy")
        elif app_settings.login_required:
            reasons.append("login required policy")

    if all_whitelists or app_settings.login_required or view_data["login_required"]:
        reasons += _whitelist_reasons(
            middleware,
            view_data,
            "login",
            app_settings.LOGIN_EXEMPT_WHITELIST,
            app_settings.login_exempt_whitelist,
            app_settings.LOGIN_EXEMPT_FUZZY_WHITELIST,
        )
    if all_whitelists or app_settings.strict_policy:
        reasons += _whitelist_reasons(
            middleware,
            view_data,
            "strict",
            app_settings.STRICT_POLICY_WHITELIST,
            app_settings.strict_policy_whitelist,
            app_settings.STRICT_POLICY_FUZZY_WHITELIST,
        )

    if middleware.is_special_route(view_data):
        reasons.append("static, media, favicon, or websocket route")
    if middleware.verify_redirect_route(view_data["view_class"]):
        reasons.append("RedirectView")

    return reasons or ["loose policy"]


def _view_wrappers(view_func: Callable[..., Any]) -> Iterator[Callable[..., Any]]:
    """Yield the view function and the functions it wraps: through __wrapped__, which functools.wraps sets, and
    through the closures, a few levels deep."""
    to_check: list[tuple[Callable[..., Any] | None, int]] = [(view_func, 0)]
    checked = set()
    while to_check:
        func, depth = to_check.pop()
        if func is None or id(func) in checked or depth > 5:
            continue
        checked.add(id(func))
        yield func
        to_check.append((getattr(func, "__wrapped__", None), depth + 1))
        for cell in getattr(func, "__closure__", None) or ():
            try:
                contents = cell.cell_contents
            except ValueError:
                # An empty cell, for a variable that isn't set yet.
                continue
            for item in contents if isinstance(contents, (list, tuple)) else (contents,):
                if callable(item) and not isinstance(item, type):
                    to_check.append((item, depth + 1))


def _admin_checks_staff_login(view_func: Callable[..., Any]) -> bool:
    """Whether the admin's admin_view() wrapper, which sends users who aren't logged-in staff to the admin's login page,
    protects the view. It keeps the AdminSite, or the ModelAdmin for a model's pages, in its closure, and sets no
    attributes to find it by, unlike Django's login_required."""
    for func in _view_wrappers(view_func):
        for cell in getattr(func, "__closure__", None) or ():
            try:
                contents = cell.cell_contents
            except ValueError:
                # An empty cell, for a variable that isn't set yet.
                continue
            if isinstance(contents, (AdminSite, BaseModelAdmin)):
                return True
    return False


def _permissions_text(view_data: dict[str, Any]) -> str:
    """The view's permissions, as "one of: ..." and "all of: ..."."""
    parts = []
    if view_data["one_of_permissions"]:
        parts.append("one of: " + ", ".join(view_data["one_of_permissions"]))
    if view_data["full_permissions"]:
        parts.append("all of: " + ", ".join(view_data["full_permissions"]))
    return "; ".join(parts)


def view_access(middleware: "AuthMiddleware", url: ViewURL) -> ViewAccess:
    """Who can open the view, as AuthMiddleware decides for an anonymous user and a logged-in user.

    The middleware's login_required_hook() and permission_required_hook() need a request, so they aren't included.
    """
    # Imported here: the sidebar template tags import the menu and admin menu modules, which the system checks
    # don't need at startup.
    from adminlte2_pdq.templatetags.sidebar_menu import view_checks_login_itself  # noqa: PLC0415

    view_data = middleware.parse_view_data(url.path, url.match, update_view=False)
    # Django's own login_required, permission_required, and access mixins, and the admin's staff login, send
    # logged-out users to the login page whatever the policy says. The package's own decorators and mixins are read
    # from the view data instead.
    admin_staff_login = not view_data["decorator_name"] and _admin_checks_staff_login(url.match.func)
    django_login_check = (
        not view_data["decorator_name"]
        and not admin_staff_login
        and view_checks_login_itself(url.match.func, view_data["view_class"])
    )
    permissions = _permissions_text(view_data)

    # An access sample page is only available under the policies its decorator works for. Under the others, the
    # middleware handles it as a page that doesn't exist.
    if not access_sample_available(view_data["fully_qualified_url_name"]):
        return ViewAccess(url, UNAVAILABLE, ["access sample page for another policy"], permissions)

    try:
        middleware.check_configuration_errors(None, view_data)
    except ImproperlyConfigured as error:
        # The first sentence of the error says what conflicts.
        problem = str(error).replace("AdminLtePdq Error: ", "").split(". ")[0]
        reasons = _reasons(middleware, view_data, admin_staff_login, django_login_check, all_whitelists=True)
        return ViewAccess(url, ERRORS, [*reasons, problem], permissions)

    reasons = _reasons(middleware, view_data, admin_staff_login, django_login_check)

    # The same login and permission rules as AuthMiddleware, for an anonymous user and for a logged-in user without
    # permissions. There is no request, and the base AuthMiddleware's hooks don't use one.
    anonymous_passes = (
        view_data["allow_anonymous_access"] is True
        or middleware.is_login_whitelisted(view_data)
        or middleware.is_special_route(view_data)
    )
    requires_login = (
        admin_staff_login
        or django_login_check
        or ((app_settings.login_required or view_data["login_required"]) and not anonymous_passes)
    )
    permission_decorator = view_data["decorator_name"] in ("permission_required", "permission_required_one")
    requires_permissions = (app_settings.strict_policy or permission_decorator) and not (
        middleware.view_is_permission_exempt(None, view_data)
    )

    if requires_permissions:
        if permissions:
            return ViewAccess(url, PERMISSIONS, reasons, permissions)
        # The adminlte2_pdq.W001 system check warns about these views.
        return ViewAccess(url, NO_ONE, [*reasons, "requires permissions, but none are set"], permissions)
    if requires_login:
        return ViewAccess(url, LOGIN, reasons, permissions)
    return ViewAccess(url, ANYONE, reasons, permissions)


def auth_middleware_installed() -> bool:
    """Whether MIDDLEWARE lists AuthMiddleware, or a subclass of it."""
    # Imported here, as in project_view_access().
    from adminlte2_pdq.middleware import AuthMiddleware  # noqa: PLC0415

    for entry in settings.MIDDLEWARE:
        try:
            middleware_class = import_string(entry)
        except ImportError:
            continue
        if isinstance(middleware_class, type) and issubclass(middleware_class, AuthMiddleware):
            return True
    return False


def project_view_access() -> Iterator[ViewAccess]:
    """Yield a ViewAccess for every view of the project, in URL configuration order.

    The base AuthMiddleware decides, even when MIDDLEWARE lists a subclass: a subclass's hooks need a request.
    """
    # Imported here: the middleware imports the package's settings and menus, which the system checks don't need
    # until they run.
    from adminlte2_pdq.middleware import AuthMiddleware  # noqa: PLC0415

    # Only the middleware's checks are used here. It never calls the view, so the response doesn't matter.
    middleware = AuthMiddleware(lambda request: HttpResponse())
    for url in view_urls():
        yield view_access(middleware, url)
