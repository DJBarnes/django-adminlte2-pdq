"""
Tests for the package's system checks.
"""

# System Imports.

# Third-Party Imports.
from django.conf import settings
from django.core import checks
from django.test import SimpleTestCase, override_settings

# Internal Imports.
from adminlte2_pdq.checks import REMOVED_SETTINGS, check_removed_settings, check_views_define_permissions
from adminlte2_pdq.view_access import view_urls
from tests.django_adminlte2_pdq.django_test_project import views


BROKEN_VIEWS = {
    "BleedingOnePermissionMissingPermissionsView",
    "BleedingFullPermissionMissingPermissionsView",
}


def _flagged_view_names(warnings):
    return {warning.obj.__name__ for warning in warnings}


class ViewsDefinePermissionsCheckTestCase(SimpleTestCase):
    """Tests for the adminlte2_pdq.W001 check."""

    def test__registered_automatically(self):
        """The check runs with Django's system checks, with no project setup."""
        warnings = checks.run_checks(tags=["adminlte2_pdq"])

        self.assertEqual(BROKEN_VIEWS, _flagged_view_names(warnings))
        self.assertEqual({"adminlte2_pdq.W001"}, {warning.id for warning in warnings})

    def test__loose_mode(self):
        """Only views that explicitly require permissions are checked."""
        self.assertEqual(BROKEN_VIEWS, _flagged_view_names(check_views_define_permissions(None)))

    @override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
    def test__strict_mode(self):
        """In strict mode, views without a decorator or mixin also need permissions, function and class based.

        Views exempt from permissions aren't listed: whitelisted views (such as the package's home, sample form,
        and demo pages), the Django admin, and redirect views. The test project's home and demo_css views are
        listed: their no-slash routes aren't in the whitelist. So are the views with Django's own login_required or
        LoginRequiredMixin, which don't define permissions, and the async view without a decorator.
        """
        warnings = check_views_define_permissions(None)

        self.assertEqual(
            BROKEN_VIEWS
            | {
                "StandardView",
                "standard_view",
                "async_standard_view",
                "home",
                "demo_css",
                "DjangoLoginRequiredView",
                "django_login_required_view",
            },
            _flagged_view_names(warnings),
        )
        # The package's own home and demo_css routes are whitelisted, so each view is listed once, for its test route.
        self.assertEqual(
            {"home": ["(/tests/home)"], "demo_css": ["(/tests/demo-css-no-slash)"]},
            {
                name: [warning.msg.split(" ")[4] for warning in warnings if warning.obj.__name__ == name]
                for name in ("home", "demo_css")
            },
        )

    @override_settings(
        MIDDLEWARE=[entry for entry in settings.MIDDLEWARE if entry != "adminlte2_pdq.middleware.AuthMiddleware"]
    )
    def test__middleware_not_installed(self):
        """Without AuthMiddleware the check does nothing."""
        self.assertEqual([], check_views_define_permissions(None))

    @override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
    def test__views_are_not_changed(self):
        """The check doesn't set admin_pdq_data on views, as the middleware does during requests."""
        had_data = "admin_pdq_data" in views.StandardView.__dict__
        check_views_define_permissions(None)

        self.assertEqual(had_data, "admin_pdq_data" in views.StandardView.__dict__)

    def test__other_url_entries_are_skipped(self):
        """URL list entries that are neither a URL pattern nor an include are skipped."""

        class OtherEntry:
            pattern = "other/"

        self.assertEqual(list(view_urls([OtherEntry()])), [])


class RemovedSettingsCheckTestCase(SimpleTestCase):
    """Tests for the adminlte2_pdq.W002 check."""

    def test__no_removed_settings(self):
        """A project that sets none of the removed names gets no warning."""
        self.assertEqual([], check_removed_settings(None))

    def test__removed_setting(self):
        """Each removed name the project sets gets a warning that names its replacement."""
        for old_name, new_name in REMOVED_SETTINGS.items():
            with self.subTest(setting=old_name), override_settings(**{old_name: "value"}):
                (warning,) = check_removed_settings(None)

                self.assertEqual("adminlte2_pdq.W002", warning.id)
                self.assertIn(old_name, warning.msg)
                self.assertIn(f"Rename it to {new_name}.", warning.hint)

    @override_settings(REGISTER_ROUTE="old", ADMINLTE2_STRICT_POLICY_SERVE_404_FUZZY_WHITELIST=["/old/"])
    def test__registered_automatically(self):
        """The check runs with Django's system checks, with one warning for each removed name."""
        warnings = [warning for warning in checks.run_checks(tags=["adminlte2_pdq"]) if warning.id.endswith("W002")]

        self.assertEqual(2, len(warnings))
