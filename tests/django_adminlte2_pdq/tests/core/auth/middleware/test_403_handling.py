"""
Tests for AuthMiddleware's handling of failed permission checks (403s) in strict mode.
"""

# System Imports.

# Third-Party Imports.
from django.contrib.messages import get_messages
from django.test import override_settings
from django.urls import reverse
from pytest import warns

# Internal Imports.
from adminlte2_pdq.app_settings import app_settings
from .base_test_case import MiddlewareBaseTestCase


# Module Variables.
SERVE_403_FUZZY_WHITELIST = ("/tests/",)


@override_settings(DEBUG=True)
@override_settings(ADMINLTE2_USE_LOGIN_REQUIRED=True)
@override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
class StrictMode403HandlingTestCase(MiddlewareBaseTestCase):
    """Test the 403 handling in strict mode."""

    @override_settings(DEBUG=False)
    def test__view_without_decorator_or_mixin_in_production__both_view_types(self):
        """In production, function and class views without a decorator or mixin log the same problem."""
        self.client.force_login(self.test_user_no_perms)

        for view_type, view_name, kind in (
            ("function", "standard_view", "decorator"),
            ("class", "StandardView", "mixin"),
        ):
            with self.subTest(view_type=view_type):
                with self.assertLogs("adminlte2_pdq.middleware", level="ERROR") as logs:
                    self.client.get(reverse(f"adminlte2_pdq_tests:{view_type}-standard"))

                self.assertEqual(1, len(logs.output))
                self.assertIn(f"the {view_type}-based view '{view_name}' does not have any {kind}s set", logs.output[0])

    @override_settings(DEBUG=False)
    def test__view_without_permissions_in_production(self):
        """In production, a view that no user can open, here a class view without a mixin in strict mode, logs the
        problem, and the user gets the 403 handling: a redirect home with the 403 production message."""
        self.client.force_login(self.test_user_no_perms)

        with self.assertLogs("adminlte2_pdq.middleware", level="ERROR") as logs:
            response = self.client.get(reverse("adminlte2_pdq_tests:class-standard"))

        self.assertEqual(["ERROR:adminlte2_pdq.middleware:" + self.pdq_strict__no_mixins_message], logs.output)
        self.assertRedirects(response, reverse("adminlte2_pdq:home"), fetch_redirect_response=False)
        self.assertEqual(
            [app_settings.RESPONSE_403_PRODUCTION_MESSAGE],
            [str(message) for message in get_messages(response.wsgi_request)],
        )


@override_settings(DEBUG=True)
@override_settings(ADMINLTE2_USE_LOGIN_REQUIRED=True)
@override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
@override_settings(ADMINLTE2_STRICT_POLICY_SERVE_403_FUZZY_WHITELIST=SERVE_403_FUZZY_WHITELIST)
class Serve403FuzzyWhitelistTestCase(MiddlewareBaseTestCase):
    """Urls in the serve-403 fuzzy whitelist get a 403 response instead of a redirect home."""

    def test__anonymous_user(self):
        """Anonymous users still go to the login page."""
        response = self.client.get(
            reverse("adminlte2_pdq_tests:class-full-permissions-required-as-string"), follow=True
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Login")

    def test__user_without_permissions(self):
        """A user without the view's permissions gets a 403."""
        self.client.force_login(self.test_user_no_perms)

        response = self.client.get(
            reverse("adminlte2_pdq_tests:class-full-permissions-required-as-string"), follow=True
        )

        self.assertEqual(response.status_code, 403)

    def test__view_without_permissions(self):
        """A view that no user can open, here a class view without a mixin in strict mode, gets a 403, with a
        warning."""
        self.client.force_login(self.test_user_no_perms)

        with warns(Warning) as warning_info:
            response = self.client.get(reverse("adminlte2_pdq_tests:class-standard"), follow=True)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            {(RuntimeWarning, self.pdq_strict__no_mixins_message)},
            {(warn.category, warn.message.args[0]) for warn in warning_info},
        )
