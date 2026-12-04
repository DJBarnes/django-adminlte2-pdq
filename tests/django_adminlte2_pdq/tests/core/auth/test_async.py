"""
Tests for async views: the decorators on async views, and AuthMiddleware under ASGI.
"""

# System Imports.

# Third-Party Imports.
# asgiref's iscoroutinefunction, as the decorators and middleware use: see the comment in decorators.py.
from asgiref.sync import iscoroutinefunction
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

# Internal Imports.
from adminlte2_pdq.decorators import (
    allow_anonymous_access,
    allow_without_permissions,
    login_required,
    permission_required,
    permission_required_one,
)
from adminlte2_pdq.middleware import AuthMiddleware


# Module Variables.
UserModel = get_user_model()
LOGIN = "/accounts/login/"
HOME = "/home/"


def _create_users():
    """A user with auth.add_foo and auth.change_foo, one with auth.add_foo, and one without permissions."""
    content_type = ContentType.objects.get_for_model(Permission)
    add_foo = Permission.objects.create(name="add_foo", codename="add_foo", content_type=content_type)
    change_foo = Permission.objects.create(name="change_foo", codename="change_foo", content_type=content_type)
    full_user = UserModel.objects.create(username="johnfull", password="qwerty")
    full_user.user_permissions.add(add_foo, change_foo)
    partial_user = UserModel.objects.create(username="janepartial", password="qwerty")
    partial_user.user_permissions.add(add_foo)
    none_user = UserModel.objects.create(username="joenone", password="qwerty")
    return full_user, partial_user, none_user


class AsyncDecoratorsTestCase(TestCase):
    """Each decorator on an async view, without the middleware: the decorated view is async, and checks the user from
    request.auser(), as Django's decorators do."""

    @classmethod
    def setUpTestData(cls):
        cls.full_user, cls.partial_user, cls.none_user = _create_users()

    async def call(self, view, user):
        """Call the async view as the user, as Django's AuthenticationMiddleware sets up the request."""
        request = RequestFactory().get("/some/page/")
        request.user = user

        async def auser():
            return user

        request.auser = auser
        return await view(request)

    @staticmethod
    def decorate(decorator):
        """An async view with the decorator."""

        @decorator
        async def a_view(request):
            return HttpResponse("foobar")

        return a_view

    async def test__decorated_views_are_async(self):
        """Each decorator keeps an async view async, so Django runs it in the event loop."""
        decorators = {
            "allow_anonymous_access": allow_anonymous_access,
            "login_required": login_required,
            "allow_without_permissions": allow_without_permissions,
            "permission_required_one": permission_required_one("auth.add_foo"),
            "permission_required": permission_required("auth.add_foo"),
        }
        for name, decorator in decorators.items():
            with self.subTest(decorator=name):
                self.assertTrue(iscoroutinefunction(self.decorate(decorator)))  # ty: ignore[deprecated]

    async def test__allow_anonymous_access(self):
        """Anyone can access the view."""
        view = self.decorate(allow_anonymous_access)
        for user in (AnonymousUser(), self.none_user):
            with self.subTest(user=str(user)):
                self.assertEqual(200, (await self.call(view, user)).status_code)

    async def test__login_required_decorators(self):
        """login_required and allow_without_permissions send anonymous users to the login page, and let logged-in
        users in."""
        for name, decorator in (
            ("login_required", login_required),
            ("allow_without_permissions", allow_without_permissions),
        ):
            view = self.decorate(decorator)
            with self.subTest(decorator=name):
                response = await self.call(view, AnonymousUser())

                self.assertEqual(302, response.status_code)
                self.assertEqual(f"{LOGIN}?next=/some/page/", response["Location"])
                self.assertEqual(200, (await self.call(view, self.none_user)).status_code)

    @override_settings(ADMINLTE2_USE_LOGIN_NEXT=False)
    async def test__login_required__without_next(self):
        """With ADMINLTE2_USE_LOGIN_NEXT off, the redirect has no "next", as for a sync view."""
        response = await self.call(self.decorate(login_required), AnonymousUser())

        self.assertEqual(LOGIN, response["Location"])

    async def test__allow_without_permissions__login_whitelisted(self):
        """A view the middleware marks as login whitelisted doesn't require login."""

        @allow_without_permissions
        async def a_view(request):
            return HttpResponse("foobar")

        request = RequestFactory().get("/some/page/")
        request.user = AnonymousUser()
        request.admin_pdq_login_whitelisted = True

        self.assertEqual(200, (await a_view(request)).status_code)

    async def test__permission_decorators(self):
        """The permission decorators check the permissions with the async user methods. Anonymous users go to the
        login page, logged-in users without the permissions to the home page."""
        # (decorator, users who pass, users who don't).
        cases = {
            "permission_required_one": (
                permission_required_one(["auth.add_foo", "auth.change_foo"]),
                (self.full_user, self.partial_user),
                (self.none_user,),
            ),
            "permission_required": (
                permission_required(["auth.add_foo", "auth.change_foo"]),
                (self.full_user,),
                (self.partial_user, self.none_user),
            ),
        }
        for name, (decorator, passing, failing) in cases.items():
            view = self.decorate(decorator)
            for user in passing:
                with self.subTest(decorator=name, user=user.username):
                    self.assertEqual(200, (await self.call(view, user)).status_code)
            for user in failing:
                with self.subTest(decorator=name, user=user.username):
                    self.assertEqual(HOME, (await self.call(view, user))["Location"])
            with self.subTest(decorator=name, user="anonymous"):
                self.assertEqual(f"{LOGIN}?next=/some/page/", (await self.call(view, AnonymousUser()))["Location"])

    async def test__permission_decorators__raise_exception(self):
        """With raise_exception, a user without the permissions gets PermissionDenied."""
        for decorator in (permission_required_one, permission_required):
            view = self.decorate(decorator("auth.add_foo", raise_exception=True))
            with self.subTest(decorator=decorator.__name__), self.assertRaises(PermissionDenied):
                await self.call(view, self.none_user)


class AsyncMiddlewareTestCase(TestCase):
    """AuthMiddleware under ASGI, with the async views in the test project: the middleware is async when the request
    is, and makes the same decisions as for sync views."""

    @classmethod
    def setUpTestData(cls):
        cls.full_user, cls.partial_user, cls.none_user = _create_users()

    def test__async_capable(self):
        """The middleware is async when the next handler is, and sync when it is sync."""

        async def async_get_response(request):
            return HttpResponse()

        self.assertTrue(iscoroutinefunction(AuthMiddleware(async_get_response)))  # ty: ignore[deprecated]
        self.assertFalse(iscoroutinefunction(AuthMiddleware(lambda request: HttpResponse())))  # ty: ignore[deprecated]

    async def get(self, name, user=None):
        """Get the async test view with the URL name as the user, through the ASGI handler."""
        if user is not None:
            await self.async_client.aforce_login(user)
        return await self.async_client.get(reverse(f"adminlte2_pdq_tests:{name}"))

    async def test__loose_policy(self):
        """The decorators' checks: the middleware lets the request through to the async view, or redirects."""
        # (URL name, user, expected status, expected redirect).
        cases = (
            ("async-standard", None, 200, None),
            ("async-login-required", None, 302, LOGIN),
            ("async-login-required", "none_user", 200, None),
            ("async-one-permission-required", "partial_user", 200, None),
            ("async-one-permission-required", "none_user", 302, HOME),
            ("async-full-permissions-required", "full_user", 200, None),
            ("async-full-permissions-required", "partial_user", 302, HOME),
            ("async-full-permissions-required", None, 302, LOGIN),
        )
        for name, user, status, location in cases:
            with self.subTest(view=name, user=user or "anonymous"):
                await self.async_client.alogout()
                response = await self.get(name, getattr(self, user) if user else None)

                self.assertEqual(status, response.status_code)
                if location:
                    self.assertTrue(response["Location"].startswith(location), response["Location"])
                else:
                    self.assertIn(b"async", response.content)

    @override_settings(ADMINLTE2_USE_LOGIN_REQUIRED=True)
    async def test__login_required_policy(self):
        """Under the login required policy, a view without a decorator requires login too."""
        response = await self.get("async-standard")

        self.assertTrue(response["Location"].startswith(LOGIN))
        self.assertEqual(200, (await self.get("async-standard", self.none_user)).status_code)

    async def test__configuration_error(self):
        """A configuration error raised by the checks reaches the caller, as for a sync request: the strict mode
        decorators raise ImproperlyConfigured under the loose policy."""
        with self.assertRaises(ImproperlyConfigured):
            await self.get("async-allow-anonymous-access")

    @override_settings(ADMINLTE2_USE_STRICT_POLICY=True)
    async def test__strict_policy(self):
        """Under the strict policy, a view without a decorator sends logged-in users home with a message,
        allow_anonymous_access lets anyone in, and allow_without_permissions lets logged-in users in."""
        response = await self.get("async-standard", self.full_user)
        self.assertEqual(HOME, response["Location"])

        self.assertEqual(200, (await self.get("async-allow-without-permissions", self.none_user)).status_code)

        await self.async_client.alogout()
        self.assertEqual(200, (await self.get("async-allow-anonymous-access")).status_code)
        self.assertTrue((await self.get("async-allow-without-permissions"))["Location"].startswith(LOGIN))

    async def test__view_data_on_response(self):
        """The view's data is on the response of a decorated view, as for a sync request."""
        response = await self.get("async-login-required", self.none_user)

        self.assertEqual("login_required", response.admin_pdq_data["decorator_name"])
