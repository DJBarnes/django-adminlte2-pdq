"""
Tests for AuthMiddleware's login_required_hook() and permission_required_hook(), which a subclass overrides to let
more requests through.
"""

# System Imports.

# Third-Party Imports.
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpRequest
from django.test import TestCase, override_settings
from django.urls import reverse

# Internal Imports.
from adminlte2_pdq.middleware import AuthMiddleware


# Module Variables.
UserModel = get_user_model()
LOGIN = "/accounts/login/"
HOME = "/home/"
# The test project's middleware, with the hook subclass below in place of AuthMiddleware.
HOOK_MIDDLEWARE = [
    f"{__name__}.HookMiddleware" if entry == "adminlte2_pdq.middleware.AuthMiddleware" else entry
    for entry in settings.MIDDLEWARE
]


class HookMiddleware(AuthMiddleware):
    """Lets requests with the X-Allow-Login header past the login check, and requests with the X-Allow-Permissions
    header past the permission check."""

    def login_required_hook(self, request: HttpRequest) -> bool:
        return "X-Allow-Login" in request.headers

    def permission_required_hook(self, request: HttpRequest) -> bool:
        return "X-Allow-Permissions" in request.headers


@override_settings(MIDDLEWARE=HOOK_MIDDLEWARE)
class HooksTestCase(TestCase):
    """A view without a decorator, behind the hooks of an AuthMiddleware subclass."""

    def setUp(self):
        self.url = reverse("adminlte2_pdq_tests:function-standard")

    @override_settings(ADMINLTE2_USE_LOGIN_REQUIRED=True)
    def test__login_required_hook(self):
        """Under the login required policy, an anonymous user goes to the login page, unless the hook lets the
        request through."""
        self.assertTrue(self.client.get(self.url)["Location"].startswith(LOGIN))
        self.assertEqual(200, self.client.get(self.url, headers={"X-Allow-Login": "yes"}).status_code)

    @override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
    def test__permission_required_hook(self):
        """Under the strict policy, no user can open a view without a decorator, and the middleware logs it as an
        error, unless the hook lets the request through. Then the view loads, and nothing is logged."""
        self.client.force_login(UserModel.objects.create(username="hook_user"))

        with self.assertLogs("adminlte2_pdq.middleware", "ERROR"):
            self.assertEqual(HOME, self.client.get(self.url)["Location"])

        with self.assertNoLogs("adminlte2_pdq.middleware", "ERROR"):
            response = self.client.get(self.url, headers={"X-Allow-Permissions": "yes"})
        self.assertEqual(200, response.status_code)
