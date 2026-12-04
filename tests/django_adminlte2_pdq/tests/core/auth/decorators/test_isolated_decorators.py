"""
Tests for Decorators
"""

# System Imports.

# Third-Party Imports.
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings

# Internal Imports.
from adminlte2_pdq.decorators import (
    allow_anonymous_access,
    login_required,
    allow_without_permissions,
    permission_required,
    permission_required_one,
)


# Module Variables.
UserModel = get_user_model()
WHITELIST_VIEWS = [
    "adminlte2_pdq_tests:function-standard",
    "adminlte2_pdq_tests:function-allow-anonymous-access",
    "adminlte2_pdq_tests:function-login-required",
    "adminlte2_pdq_tests:function-allow-without-permissions",
    "adminlte2_pdq_tests:function-one-permission-required",
    "adminlte2_pdq_tests:function-full-permissions-required",
]


class TestIsolatedDecorators(TestCase):
    """Test logic that DOES NOT seem to touch/trigger middleware.

    Thus, this tests Decorator logic for projects that do not have the package middleware enabled.
    With middleware disabled, these should function the same regardless of if project
    strict/login_required/loose mode is set. And basically function exactly as each decorator name indicates.
    """

    def setUp(self):
        self.permission_content_type = ContentType.objects.get_for_model(Permission)
        self.factory = RequestFactory()

        Permission.objects.create(
            name="add_foo",
            codename="add_foo",
            content_type=self.permission_content_type,
        )
        Permission.objects.create(
            name="change_foo",
            codename="change_foo",
            content_type=self.permission_content_type,
        )

        # Add permissions auth.add_foo and auth.change_foo to full_user.
        full_perms = Permission.objects.filter(codename__in=("add_foo", "change_foo"))
        self.full_user = UserModel.objects.create(username="johnfull", password="qwerty")
        self.full_user.user_permissions.add(*full_perms)

        # Add permission auth.add_foo to partial_user.
        partial_perms = Permission.objects.filter(codename="add_foo")
        self.partial_user = UserModel.objects.create(username="janepartial", password="qwerty")
        self.partial_user.user_permissions.add(*partial_perms)

        # Add no permissions to none_user.
        self.none_user = UserModel.objects.create(username="joenone", password="qwerty")

        self.anonymous_user = AnonymousUser()

    # region Allow Anonymous Tests

    def test__allow_anonymous_decorator__allows_authenticated_access(self):
        """Without middleware, this is effectively identical to no authentication decorators."""

        @allow_anonymous_access
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)

    def test__allow_anonymous_decorator__allows_anonymous_access(self):
        """Without middleware, this is effectively identical to no authentication decorators."""

        @allow_anonymous_access
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.anonymous_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)

    # endregion Allow Anonymous Tests

    # region Login Required Tests

    def test__login_required_decorator__allows_authenticated_access(self):
        """Test login_required decorator works"""

        @login_required
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)

    def test__login_required_decorator__prevents_anonymous_access(self):
        """Test login_required decorator works when user not logged in"""

        @login_required
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.anonymous_user
        response = a_view(request)

        self.assertEqual(response.status_code, 302)

    # endregion Login Required Tests

    # region Allow Without Permissions Tests

    def test__allow_without_permissions_decorator__allows_authenticated_access(self):
        """Without middleware, this is effectively identical to login_required."""

        @allow_without_permissions
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)

    def test__allow_without_permissions_decorator__prevents_anonymous_access(self):
        """Without middleware, this is effectively identical to login_required."""

        @allow_without_permissions
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.anonymous_user
        response = a_view(request)

        self.assertEqual(response.status_code, 302)

    # endregion Allow Without Permissions Tests

    # region One Permission Required Tests

    def test__permission_required_one__allows_access_when_permission_is_a_string(self):
        """Test permission_required_one works when permission is a string"""

        @permission_required_one("auth.add_foo")
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            a_view.permission_required_one,  # ty: ignore[missing-attribute]
            ("auth.add_foo",),
        )

    def test__permission_required_one__allows_access_when_user_has_all(self):
        """Test permission_required_one work when user has all"""

        @permission_required_one(("auth.add_foo", "auth.change_foo"))
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            a_view.permission_required_one,  # ty: ignore[missing-attribute]
            ("auth.add_foo", "auth.change_foo"),
        )

    def test__permission_required_one__allows_access_when_user_has_one(self):
        """Test permission_required_one works when user has one"""

        @permission_required_one(("auth.add_foo", "auth.change_foo"))
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.partial_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            a_view.permission_required_one,  # ty: ignore[missing-attribute]
            ("auth.add_foo", "auth.change_foo"),
        )

    def test__permission_required_one__prevents_access_when_user_has_none(self):
        """Test permission_required_one works when user has none"""

        @permission_required_one(("auth.add_foo", "auth.change_foo"))
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.none_user
        response = a_view(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            a_view.permission_required_one,  # ty: ignore[missing-attribute]
            ("auth.add_foo", "auth.change_foo"),
        )

    def test__permission_required_one__prevents_access_when_user_has_none_and_raise_exception(self):
        """Test permission_required_one works when user has none and raise exception"""

        @permission_required_one(("auth.add_foo", "auth.change_foo"), raise_exception=True)
        def a_view(request):
            return HttpResponse("foobar")

        with self.assertRaises(PermissionDenied):
            request = self.factory.get("/rand")
            request.user = self.none_user
            response = a_view(request)

            self.assertEqual(response.status_code, 302)
            self.assertEqual(
                a_view.permission_required_one,  # ty: ignore[missing-attribute]
                ("auth.add_foo", "auth.change_foo"),
            )

    def test__permission_required_one__raises_error_when_permission_is_unknown_type(self):
        """Test permission_required_one raises error when permission type is unknown type"""

        with self.assertRaises(TypeError) as cm:
            # Create view with a permission required one of the built-in "max" function, which is NOT a permission.
            @permission_required_one(max, raise_exception=True)  # ty: ignore[invalid-argument-type]
            def a_view(request):
                return HttpResponse("foobar")

        self.assertEqual(
            str(cm.exception),
            f"Unknown type ({type(max)}) for permission. Expected list, tuple, or string.",
        )

    # endregion One Permission Required Tests

    # region Permission Required Tests

    def test__permission_required__allows_access_when_permission_is_a_string(self):
        """Test permission_required works when permission is a string"""

        @permission_required("auth.add_foo")
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            a_view.permission_required,  # ty: ignore[missing-attribute]
            ("auth.add_foo",),
        )

    def test__permission_required__allows_access_when_user_has_all(self):
        """Test permission_required works when user has all"""

        @permission_required(("auth.add_foo", "auth.change_foo"))
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.full_user
        response = a_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            a_view.permission_required,  # ty: ignore[missing-attribute]
            ("auth.add_foo", "auth.change_foo"),
        )

    def test__permission_required__prevents_access_when_user_has_one(self):
        """Test permission_required works when user has one"""

        @permission_required(("auth.add_foo", "auth.change_foo"))
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.partial_user
        response = a_view(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            a_view.permission_required,  # ty: ignore[missing-attribute]
            ("auth.add_foo", "auth.change_foo"),
        )

    def test__permission_required__prevents_access_when_user_has_none(self):
        """Test permission_required works when user has none"""

        @permission_required(("auth.add_foo", "auth.change_foo"))
        def a_view(request):
            return HttpResponse("foobar")

        request = self.factory.get("/rand")
        request.user = self.none_user
        response = a_view(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            a_view.permission_required,  # ty: ignore[missing-attribute]
            ("auth.add_foo", "auth.change_foo"),
        )

    def test__permission_required__prevents_access_when_user_has_none_and_raise_exception(self):
        """Test permission_required works when user has none and raise exception"""

        @permission_required(("auth.add_foo", "auth.change_foo"), raise_exception=True)
        def a_view(request):
            return HttpResponse("foobar")

        with self.assertRaises(PermissionDenied):
            request = self.factory.get("/rand")
            request.user = self.none_user
            response = a_view(request)

            self.assertEqual(response.status_code, 302)
            self.assertEqual(
                a_view.permission_required,  # ty: ignore[missing-attribute]
                ("auth.add_foo", "auth.change_foo"),
            )

    def test__permission_required__raises_error_when_permission_is_unknown_type(self):
        """Test permission_required raises error when permission type is unknown type"""

        with self.assertRaises(TypeError) as cm:
            # Create view with a permission required of the built-in "max" function, which is NOT a permission.
            @permission_required(max, raise_exception=True)  # ty: ignore[invalid-argument-type]
            def a_view(request):
                return HttpResponse("foobar")

        self.assertEqual(
            str(cm.exception),
            f"Unknown type ({type(max)}) for permission. Expected list, tuple, or string.",
        )

    # endregion Permission Required Tests


class TestDecoratorLoginNext(TestCase):
    """The decorators' redirects pass the requested url as "next", unless ADMINLTE2_USE_LOGIN_NEXT is False.

    login_required and allow_without_permissions redirect anonymous users to the login page. The permission decorators
    redirect anonymous users to the login page too, and logged-in users without the permissions to the home page.
    """

    def setUp(self):
        self.factory = RequestFactory()
        self.user = UserModel.objects.create(username="joenone", password="qwerty")

    def get(self, view, user):
        """Call the view for /some/page/?tab=1 as the user, and return the redirect location."""
        request = self.factory.get("/some/page/", {"tab": "1"})
        request.user = user
        response = view(request)
        self.assertEqual(302, response.status_code)
        return response["Location"]

    def test__login_required(self):
        """login_required passes "next" to the login page."""

        @login_required
        def a_view(request):
            return HttpResponse("foobar")

        self.assertEqual("/accounts/login/?next=/some/page/%3Ftab%3D1", self.get(a_view, AnonymousUser()))

    @override_settings(ADMINLTE2_USE_LOGIN_NEXT=False)
    def test__login_required__without_next(self):
        """With the setting off, login_required doesn't pass "next"."""

        @login_required
        def a_view(request):
            return HttpResponse("foobar")

        self.assertEqual("/accounts/login/", self.get(a_view, AnonymousUser()))

    @override_settings(ADMINLTE2_USE_LOGIN_NEXT=False)
    def test__login_required__without_next__redirect_field_name(self):
        """With the setting off, login_required doesn't pass "next", even with a redirect_field_name."""

        @login_required(redirect_field_name="return_to")
        def a_view(request):
            return HttpResponse("foobar")

        self.assertEqual("/accounts/login/", self.get(a_view, AnonymousUser()))

    def test__allow_without_permissions(self):
        """allow_without_permissions passes "next" to the login page."""

        @allow_without_permissions
        def a_view(request):
            return HttpResponse("foobar")

        self.assertEqual("/accounts/login/?next=/some/page/%3Ftab%3D1", self.get(a_view, AnonymousUser()))

    @override_settings(ADMINLTE2_USE_LOGIN_NEXT=False)
    def test__allow_without_permissions__without_next(self):
        """With the setting off, allow_without_permissions doesn't pass "next"."""

        @allow_without_permissions
        def a_view(request):
            return HttpResponse("foobar")

        self.assertEqual("/accounts/login/", self.get(a_view, AnonymousUser()))

    def test__permission_decorators(self):
        """The permission decorators send anonymous users to the login page with "next", since they may have the
        permissions once logged in, and logged-in users home without "next"."""
        for decorator in (permission_required_one, permission_required):
            with self.subTest(decorator=decorator.__name__):

                @decorator("auth.add_foo")
                def a_view(request):
                    return HttpResponse("foobar")

                self.assertEqual("/accounts/login/?next=/some/page/%3Ftab%3D1", self.get(a_view, AnonymousUser()))
                self.assertEqual("/home/", self.get(a_view, self.user))

    @override_settings(ADMINLTE2_USE_LOGIN_NEXT=False)
    def test__permission_decorators__without_next(self):
        """With the setting off, the permission decorators don't pass "next" to the login page."""
        for decorator in (permission_required_one, permission_required):
            with self.subTest(decorator=decorator.__name__):

                @decorator("auth.add_foo")
                def a_view(request):
                    return HttpResponse("foobar")

                self.assertEqual("/accounts/login/", self.get(a_view, AnonymousUser()))
                self.assertEqual("/home/", self.get(a_view, self.user))

    def test__permission_decorators__login_url(self):
        """A permission decorator's login_url is where logged-in users without the permissions go."""

        @permission_required("auth.add_foo", login_url="/no-access/")
        def a_view(request):
            return HttpResponse("foobar")

        self.assertEqual("/accounts/login/?next=/some/page/%3Ftab%3D1", self.get(a_view, AnonymousUser()))
        self.assertEqual("/no-access/", self.get(a_view, self.user))


class TestStackedPermissionDecorators(TestCase):
    """Stacked permission decorators record all of their permissions on the view, for the middleware and sidebar."""

    def test__permission_required_one_and_permission_required(self):
        """Both lists are recorded, in either order."""
        stacks = {
            "permission_required_one outside": lambda view: permission_required_one(["auth.view_foo"])(
                permission_required(["auth.add_foo"])(view)
            ),
            "permission_required outside": lambda view: permission_required(["auth.add_foo"])(
                permission_required_one(["auth.view_foo"])(view)
            ),
        }
        for name, stack in stacks.items():
            with self.subTest(stack=name):
                view = stack(lambda request: HttpResponse())

                self.assertEqual(("auth.view_foo",), view.permission_required_one)
                self.assertEqual(("auth.add_foo",), view.permission_required)

    def test__two_permission_required(self):
        """The view requires all permissions of both, without duplicates."""
        view = permission_required(["auth.add_foo", "auth.change_foo"])(
            permission_required(["auth.change_foo", "auth.view_foo"])(lambda request: HttpResponse())
        )

        self.assertIsNone(view.permission_required_one)  # ty: ignore[missing-attribute]
        self.assertEqual(("auth.change_foo", "auth.view_foo", "auth.add_foo"), view.permission_required)  # ty: ignore[missing-attribute]

    def test__two_permission_required_one(self):
        """Two "one of" lists can't be recorded as one, so stacking them raises ImproperlyConfigured."""

        def view(request):
            return HttpResponse()

        with self.assertRaises(ImproperlyConfigured) as err:
            permission_required_one(["auth.add_foo"])(permission_required_one(["auth.view_foo"])(view))

        self.assertIn("more than one permission_required_one decorator", str(err.exception))

    def test__single_decorators(self):
        """A single decorator records its own permissions, and None for the other kind."""
        one_of_view = permission_required_one("auth.add_foo")(lambda request: HttpResponse())
        full_view = permission_required("auth.add_foo")(lambda request: HttpResponse())

        self.assertEqual(
            (("auth.add_foo",), None),
            (one_of_view.permission_required_one, one_of_view.permission_required),  # ty: ignore[missing-attribute]
        )
        self.assertEqual((None, ("auth.add_foo",)), (full_view.permission_required_one, full_view.permission_required))  # ty: ignore[missing-attribute]
