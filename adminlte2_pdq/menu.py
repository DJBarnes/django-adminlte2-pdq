"""Django AdminLTE2 default Sidebar menu.

The sidebar and the demo pages use get_default_menu() and get_css_menu(), which use the home route from the current
settings. MENU and CSS_MENU have the home route from when this module was imported.
"""

# System Imports.
import copy

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings


# Default Menu
# NOTE: If this default menu is updated to include new routes,
# there is code in 'sidebar_menu.py' file that also needs to be updated.
MENU = [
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


# Used only on the demo-css pages.
# The demo views add the default menu's Profile and Samples sections when their routes are registered.
CSS_MENU = [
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


def _with_home_route(menu):
    """A copy of the menu, with its first link, the home page, set to the current ADMINLTE2_HOME_ROUTE."""
    menu = copy.deepcopy(menu)
    menu[0]["nodes"][0]["route"] = app_settings.HOME_ROUTE
    return menu


def get_default_menu():
    """The default sidebar menu, used when the project doesn't set ADMINLTE2_MENU."""
    return _with_home_route(MENU)


def get_css_menu():
    """The menu of the demo CSS pages."""
    return _with_home_route(CSS_MENU)
