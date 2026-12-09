"""Django AdminLTE2 default Sidebar menu.

The sidebar and the demo pages use get_default_menu() and get_css_menu(), which use the home route from the current
settings. MENU and CSS_MENU have the home route from when this module was imported.
"""

# System Imports.
import copy
from collections.abc import Mapping, Sequence
from typing import Any, TypedDict

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings


# A menu section, separator, tree, or link, with the keys that docs/source/menu/building_blocks.rst describes (tested
# in core/menu/test_menu_node.py). For type checkers only: menus are plain dicts, and nothing creates or checks a
# MenuNode at run time. A project that annotates its menu with list[MenuNode] gets its keys and values checked; a
# menu without the annotation isn't checked. A project that adds its own keys can extend it with a TypedDict of its
# own (see "Type Checking the Menu" in docs/source/menu/advanced.rst).
# The functional form, because "class" is a Python keyword.
MenuNode = TypedDict(
    "MenuNode",
    {
        # Sections and trees.
        "text": str,
        "nodes": list["MenuNode"],
        "separator": bool,
        # Links, and the root of a tree.
        "route": str,
        "route_args": Sequence[Any],
        "route_kwargs": Mapping[str, Any],
        "url": str,
        "icon": str,
        "hook": str,
        "hook_args": Sequence[Any],
        "hook_kwargs": Mapping[str, Any],
        "permissions": str | Sequence[str],
        "one_of_permissions": str | Sequence[str],
        "login_required": bool,
        "allow_anonymous_access": bool,
        "allow_without_permissions": bool,
        "class": str,
        "attributes": Mapping[str, Any],
        "active_requires_exact_url_match": bool,
        # Set by the sidebar while it renders the menu, not by the project.
        "title": str,
        "active": bool,
        "access_url": str,
    },
    total=False,
)


# Default Menu
# NOTE: If this default menu is updated to include new routes,
# there is code in 'sidebar_menu.py' file that also needs to be updated.
MENU: list[MenuNode] = [
    {
        "text": "Home",
        "nodes": [
            {
                "route": app_settings.HOME_ROUTE,
                "text": "Dashboard",
                "icon": "fa fa-dashboard",
            },
            {
                "route": "adminlte2_pdq:demo-css",
                "text": "Demo CSS",
                "icon": "fa fa-file",
            },
        ],
    },
    {
        "text": "Profile",
        "nodes": [
            {
                "route": "password_change",
                "text": "Change Password",
                "icon": "fa fa-lock",
            }
        ],
    },
    {
        "text": "Samples",
        "nodes": [
            {
                "route": "adminlte2_pdq:sample_form",
                "text": "Sample Form",
                "icon": "fa fa-list-alt",
            },
            {
                "route": "adminlte2_pdq:sample1",
                "text": "Sample1",
                "icon": "fa fa-group",
            },
            {
                "route": "adminlte2_pdq:sample2",
                "text": "Sample Tree",
                "icon": "fa fa-leaf",
                "nodes": [
                    {
                        "route": "adminlte2_pdq:sample2",
                        "text": "Sample2",
                        "icon": "fa fa-building",
                    },
                ],
            },
        ],
    },
]


# The sample pages for each decorator and mixin, with the policies each works under. The default menu shows each page
# under its policies, in its Decorators or Mixins section, and the middleware handles it as a page that doesn't exist
# under the others (see access_sample_available).
ALL_POLICIES = ("loose", "login_required", "strict")
ACCESS_SAMPLE_PAGES: list[dict[str, Any]] = [
    {
        "route": f"adminlte2_pdq:sample_{kind}_{name}",
        "text": text,
        "icon": icon,
        "policies": policies,
        "kind": kind,
    }
    for kind in ("decorator", "mixin")
    for name, text, icon, policies in (
        ("login_required", "Login Required", "fa fa-sign-in", ("loose",)),
        ("allow_anonymous_access", "Anonymous Access", "fa fa-globe", ("login_required", "strict")),
        ("allow_without_permissions", "Without Permissions", "fa fa-unlock", ("strict",)),
        ("permission_required", "Permission Required", "fa fa-key", ALL_POLICIES),
        ("permission_required_one", "Permission Required One", "fa fa-check", ALL_POLICIES),
        ("both_permission_checks", "Both Permission Checks", "fa fa-lock", ALL_POLICIES),
    )
]


def current_policy() -> str:
    """The project's policy: "strict", "login_required", or "loose"."""
    if app_settings.strict_policy:
        return "strict"
    if app_settings.login_required:
        return "login_required"
    return "loose"


def access_sample_available(route: str) -> bool:
    """Whether a route is available under the current policy. Only the access sample pages depend on the policy."""
    for page in ACCESS_SAMPLE_PAGES:
        if route == page["route"]:
            return current_policy() in page["policies"]
    return True


# Used only on the demo-css pages.
# The demo views add the default menu's Profile and Samples sections when their routes are registered.
CSS_MENU: list[MenuNode] = [
    {
        "text": "Home",
        "nodes": [
            {
                "route": app_settings.HOME_ROUTE,
                "text": "Dashboard",
                "icon": "fa fa-dashboard",
            },
            {
                "text": "Demo CSS",
                "icon": "fa fa-file",
                "nodes": [
                    {
                        "route": "adminlte2_pdq:demo-css",
                        "text": "Demo CSS Home",
                        "icon": "fa fa-home",
                        "active_requires_exact_url_match": True,
                    },
                    {
                        "route": "adminlte2_pdq:demo-css-typography",
                        "text": "Typography",
                        "icon": "fa fa-text-width",
                    },
                    {
                        "route": "adminlte2_pdq:demo-css-widgets",
                        "text": "Widgets",
                        "icon": "fa fa-th",
                    },
                    {
                        "text": "UI Elements",
                        "nodes": [
                            {
                                "route": "adminlte2_pdq:demo-css-ui-general",
                                "text": "General",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-alerts",
                                "text": "Alerts",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-buttons-basic",
                                "text": "Buttons | Basic",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-buttons-specialized",
                                "text": "Buttons | Specialized",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-carousels",
                                "text": "Carousels",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-labels",
                                "text": "Labels & Tooltips",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-modals",
                                "text": "Modals",
                                "icon": "fa fa-circle-o",
                            },
                            {
                                "route": "adminlte2_pdq:demo-css-full-span-links",
                                "text": "Full-Span Links",
                                "icon": "fa fa-circle-o",
                            },
                        ],
                        "icon": "fa fa-laptop",
                    },
                    {
                        "route": "adminlte2_pdq:demo-css-boxes-standard",
                        "text": "Boxes | Standard",
                        "icon": "fa fa-square-o",
                    },
                    {
                        "route": "adminlte2_pdq:demo-css-boxes-solid",
                        "text": "Boxes | Solid",
                        "icon": "fa fa-square",
                    },
                    {
                        "route": "adminlte2_pdq:demo-css-tables",
                        "text": "Tables",
                        "icon": "fa fa-table",
                    },
                    {
                        "route": "adminlte2_pdq:demo-css-forms",
                        "text": "Forms",
                        "icon": "fa fa-square-o",
                    },
                ],
            },
        ],
    },
]


def _with_home_route(menu: list[MenuNode]) -> list[MenuNode]:
    """A copy of the menu, with its first link, the home page, set to the current ADMINLTE2_HOME_ROUTE."""
    menu = copy.deepcopy(menu)
    menu[0]["nodes"][0]["route"] = app_settings.HOME_ROUTE
    return menu


def get_default_menu() -> list[MenuNode]:
    """The default sidebar menu, used when the project doesn't set ADMINLTE2_MENU. After its Samples section are the
    Decorators and Mixins sections, with the sample pages for the current policy."""
    menu = _with_home_route(MENU)
    for kind, section_text in (("decorator", "Decorators"), ("mixin", "Mixins")):
        nodes: list[MenuNode] = [
            {"route": page["route"], "text": page["text"], "icon": page["icon"]}
            for page in ACCESS_SAMPLE_PAGES
            if page["kind"] == kind and access_sample_available(page["route"])
        ]
        menu.append({"text": section_text, "nodes": nodes})
    return menu


def get_css_menu() -> list[MenuNode]:
    """The menu of the demo CSS pages."""
    return _with_home_route(CSS_MENU)
