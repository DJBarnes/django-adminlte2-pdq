"""
Django AdminLTE2 Default URL Configuration
"""

# Third-Party Imports.
from django.urls import include, path, reverse
from django.utils.functional import lazy
from django.views.generic import RedirectView

# Internal Imports.
from . import views
from .app_settings import app_settings


def _home_url():
    """The home page's URL, from the current ADMINLTE2_HOME_ROUTE."""
    return reverse(app_settings.HOME_ROUTE)


app_name = "adminlte2_pdq"
urlpatterns = [
    # Sample pages.
    path("home/", views.home, name="home"),
    path("accounts/register/", views.register, name="register"),
    path("sample_form/", views.sample_form, name="sample_form"),
    path("sample1/", views.sample1, name="sample1"),
    path("sample2/", views.sample2, name="sample2"),
    # Demo CSS pages.
    path(
        "demo-css/",
        include(
            [
                path("boxes/standard/", views.demo_css_boxes_standard, name="demo-css-boxes-standard"),
                path("boxes/solid/", views.demo_css_boxes_solid, name="demo-css-boxes-solid"),
                path("forms/", views.demo_css_forms, name="demo-css-forms"),
                path("full-span-links/", views.demo_css_full_span_links, name="demo-css-full-span-links"),
                path("tables/", views.demo_css_tables, name="demo-css-tables"),
                path("typography/", views.demo_css_typography, name="demo-css-typography"),
                path(
                    "ui/",
                    include(
                        [
                            path("general/", views.demo_css_ui_general, name="demo-css-ui-general"),
                            path("alerts/", views.demo_css_alerts, name="demo-css-alerts"),
                            path("buttons/basic/", views.demo_css_buttons_basic, name="demo-css-buttons-basic"),
                            path(
                                "buttons/specialized/",
                                views.demo_css_buttons_specialized,
                                name="demo-css-buttons-specialized",
                            ),
                            path("carousels/", views.demo_css_carousels, name="demo-css-carousels"),
                            path("labels/", views.demo_css_labels, name="demo-css-labels"),
                            path("modals/", views.demo_css_modals, name="demo-css-modals"),
                        ]
                    ),
                ),
                path("widgets/", views.demo_css_widgets, name="demo-css-widgets"),
                path("", views.demo_css, name="demo-css"),
            ]
        ),
    ),
    # Redirects to the home page. The URL is worked out on each request, from the current ADMINLTE2_HOME_ROUTE. It
    # stays a plain RedirectView, which the middleware lets through without login or permissions.
    path(
        "",
        RedirectView.as_view(
            # A lazy string, which RedirectView works out on each request. reverse_lazy(app_settings.HOME_ROUTE)
            # would read the setting now, when the URLs load, and only reverse it later.
            url=lazy(_home_url, str)(),
            permanent=False,
        ),
    ),
]
