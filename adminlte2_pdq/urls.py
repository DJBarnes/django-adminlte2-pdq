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


def _home_url() -> str:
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
    # The decorator and mixin sample pages (see ACCESS_SAMPLE_PAGES in menu.py).
    path(
        "sample/",
        include(
            [
                path(
                    "decorator/login-required/",
                    views.sample_decorator_login_required,
                    name="sample_decorator_login_required",
                ),
                path(
                    "mixin/login-required/",
                    views.SampleMixinLoginRequiredView.as_view(),
                    name="sample_mixin_login_required",
                ),
                path(
                    "decorator/anonymous-access/",
                    views.sample_decorator_allow_anonymous_access,
                    name="sample_decorator_allow_anonymous_access",
                ),
                path(
                    "mixin/anonymous-access/",
                    views.SampleMixinAllowAnonymousAccessView.as_view(),
                    name="sample_mixin_allow_anonymous_access",
                ),
                path(
                    "decorator/without-permissions/",
                    views.sample_decorator_allow_without_permissions,
                    name="sample_decorator_allow_without_permissions",
                ),
                path(
                    "mixin/without-permissions/",
                    views.SampleMixinAllowWithoutPermissionsView.as_view(),
                    name="sample_mixin_allow_without_permissions",
                ),
                path(
                    "decorator/permission-required/",
                    views.sample_decorator_permission_required,
                    name="sample_decorator_permission_required",
                ),
                path(
                    "mixin/permission-required/",
                    views.SampleMixinPermissionRequiredView.as_view(),
                    name="sample_mixin_permission_required",
                ),
                path(
                    "decorator/permission-required-one/",
                    views.sample_decorator_permission_required_one,
                    name="sample_decorator_permission_required_one",
                ),
                path(
                    "mixin/permission-required-one/",
                    views.SampleMixinPermissionRequiredOneView.as_view(),
                    name="sample_mixin_permission_required_one",
                ),
                path(
                    "decorator/both-permission-checks/",
                    views.sample_decorator_both_permission_checks,
                    name="sample_decorator_both_permission_checks",
                ),
                path(
                    "mixin/both-permission-checks/",
                    views.SampleMixinBothPermissionChecksView.as_view(),
                    name="sample_mixin_both_permission_checks",
                ),
            ]
        ),
    ),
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
