"""Views for the demo CSS pages.

The pages show the AdminLTE elements and the package's extra CSS, and can be used to check
that the package's HTML and CSS work as expected.
"""

# System Imports.
from typing import Any

# Third-Party Imports.
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings
from adminlte2_pdq.generate_color_css import BG_NAMES
from adminlte2_pdq.menu import get_css_menu, get_default_menu
from adminlte2_pdq.templatetags.adminlte_tags import get_consistent_colors
from adminlte2_pdq.templatetags.sidebar_menu import _default_routes_are_registered


def _render_demo_page(request: HttpRequest, template_name: str, context: dict[str, Any] | None = None) -> HttpResponse:
    """Render a demo CSS page with the demo menu and color list."""
    menu = get_css_menu()
    if _default_routes_are_registered():
        # Add the default menu's sections after its first ("Home") section.
        menu += get_default_menu()[1:]

    page_context = {
        "ADMINLTE2_MENU": menu,
        "bootstrap_types": list(app_settings.DEMO_CSS_COLORS),
        "demo_css_colors": app_settings.DEMO_CSS_COLORS,
        # Name used in `bg-{color}` classes. Bootstrap's own `bg-primary`, `bg-info`, etc. are pale
        # tints, so the demo uses AdminLTE's names for those colors, unless ADMINLTE2_CONSISTENT_COLORS
        # makes them the color itself.
        "demo_bg_names": {
            name: name if "backgrounds" in get_consistent_colors() else BG_NAMES.get(name, name)
            for name in app_settings.DEMO_CSS_COLORS
        },
    }
    page_context.update(context or {})
    return render(request, f"adminlte2_demo_css/{template_name}", page_context)


def demo_css(request: HttpRequest) -> HttpResponse:
    """Demo CSS home page, which links to the other demo pages."""
    return _render_demo_page(request, "home.html")


def demo_css_alerts(request: HttpRequest) -> HttpResponse:
    """Alerts, including Django messages at each level."""
    messages.set_level(request, messages.DEBUG)
    messages.debug(request, "This is a debug message via the messages framework.")
    messages.info(request, "This is a info message via the messages framework.")
    messages.success(request, "This is a success message via the messages framework.")
    messages.warning(request, "This is a warning message via the messages framework.")
    messages.error(request, "This is a error message via the messages framework.")
    messages.add_message(request, 50, "This is an unknown level message via the messages framework.")
    return _render_demo_page(request, "alerts.html")


def demo_css_boxes_solid(request: HttpRequest) -> HttpResponse:
    """Solid boxes."""
    return _render_demo_page(request, "boxes_solid.html")


def demo_css_boxes_standard(request: HttpRequest) -> HttpResponse:
    """Standard boxes."""
    return _render_demo_page(request, "boxes_standard.html")


def demo_css_buttons_basic(request: HttpRequest) -> HttpResponse:
    """Basic buttons and button groups."""
    return _render_demo_page(request, "buttons_basic.html")


def demo_css_buttons_specialized(request: HttpRequest) -> HttpResponse:
    """App buttons and other specialized buttons."""
    return _render_demo_page(request, "buttons_specialized.html")


def demo_css_carousels(request: HttpRequest) -> HttpResponse:
    """Carousels."""
    return _render_demo_page(request, "carousels.html")


def demo_css_forms(request: HttpRequest) -> HttpResponse:
    """Form elements."""
    return _render_demo_page(request, "forms.html")


def demo_css_full_span_links(request: HttpRequest) -> HttpResponse:
    """Full-span links."""
    return _render_demo_page(request, "full_span_links.html")


def demo_css_labels(request: HttpRequest) -> HttpResponse:
    """Labels and tooltips."""
    return _render_demo_page(request, "labels.html")


def demo_css_modals(request: HttpRequest) -> HttpResponse:
    """Modals."""
    return _render_demo_page(request, "modals.html")


def demo_css_tables(request: HttpRequest) -> HttpResponse:
    """Tables."""
    return _render_demo_page(request, "tables.html")


def demo_css_typography(request: HttpRequest) -> HttpResponse:
    """Text and typography."""
    return _render_demo_page(request, "typography.html")


def demo_css_ui_general(request: HttpRequest) -> HttpResponse:
    """General UI elements, including the color palette."""
    return _render_demo_page(request, "ui_general.html")


def demo_css_widgets(request: HttpRequest) -> HttpResponse:
    """Widgets: info boxes, small boxes, and state widgets."""
    return _render_demo_page(request, "widgets.html")
