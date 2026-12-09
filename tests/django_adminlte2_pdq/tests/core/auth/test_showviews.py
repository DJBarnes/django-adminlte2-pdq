"""
Tests for the showviews management command, and the view access it lists (adminlte2_pdq.view_access).
"""

# System Imports.
from io import StringIO

# Third-Party Imports.
from django.conf import settings
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, override_settings
from django.http import HttpResponse
from django.urls import path, reverse

# Internal Imports.
from adminlte2_pdq.middleware import AuthMiddleware
from adminlte2_pdq.view_access import (
    ANYONE,
    ERRORS,
    LOGIN,
    NO_ONE,
    PERMISSIONS,
    UNAVAILABLE,
    project_view_access,
    view_access,
    view_urls,
)


def _access(name):
    """The ViewAccess of the view with the URL name."""
    for view in project_view_access():
        if view.url.match.view_name == name:
            return view
    raise AssertionError(f"No view named {name}.")


def _test_view(name):
    """The ViewAccess of the test project's view with the URL name."""
    return _access(f"adminlte2_pdq_tests:{name}")


def _rows_by_section(*args):
    """Run showviews, and return the (URL pattern, URL name, reason) rows it lists under each section heading."""
    output = StringIO()
    call_command("showviews", "--hide-app-names", *args, stdout=output)
    sections = {}
    section = None
    for line in output.getvalue().splitlines():
        if line.startswith("===== ") and " Views - " in line:
            section = line.split(" Views - ")[1].split(" =")[0]
            sections[section] = []
        elif section and line.startswith("|"):
            pattern, name, reason = (cell.strip() for cell in line.strip("|").split("|"))
            sections[section].append((pattern, name, reason))
    return sections


class ViewAccessLoosePolicyTestCase(SimpleTestCase):
    """Under the loose policy, only the decorators, mixins, and Django's own access checks limit access."""

    def test__access_and_reasons(self):
        """Each kind of view is listed by who can open it, with the reasons."""
        # (URL name, access, reasons).
        cases = (
            ("function-standard", ANYONE, ["loose policy"]),
            ("class-standard", ANYONE, ["loose policy"]),
            ("function-login-required", LOGIN, ["login_required decorator"]),
            ("class-login-required", LOGIN, ["LoginRequiredMixin"]),
            ("function-django-login-required", LOGIN, ["Django's own access check"]),
            ("class-django-login-required", LOGIN, ["Django's own access check"]),
            ("function-one-permission-required", PERMISSIONS, ["permission_required_one decorator"]),
            ("function-full-permissions-required", PERMISSIONS, ["permission_required decorator"]),
            (
                "function-stacked-permissions-required",
                PERMISSIONS,
                ["permission_required_one decorator", "permission_required decorator"],
            ),
            ("class-one-permission-required", PERMISSIONS, ["PermissionRequiredMixin"]),
            (
                "class-bleeding-one-permission-missing-permissions",
                NO_ONE,
                ["PermissionRequiredMixin", "requires permissions, but none are set"],
            ),
        )
        for name, access, reasons in cases:
            with self.subTest(view=name):
                view = _test_view(name)

                self.assertEqual(access, view.access)
                self.assertEqual(reasons, view.reasons)

    def test__async_views(self):
        """Async views are listed by their decorators, as sync views are."""
        # (URL name, access, reasons).
        cases = (
            ("async-standard", ANYONE, ["loose policy"]),
            ("async-login-required", LOGIN, ["login_required decorator"]),
            ("async-one-permission-required", PERMISSIONS, ["permission_required_one decorator"]),
            ("async-full-permissions-required", PERMISSIONS, ["permission_required decorator"]),
            ("async-allow-anonymous-access", ERRORS, None),
        )
        for name, access, reasons in cases:
            with self.subTest(view=name):
                view = _test_view(name)

                self.assertEqual(access, view.access)
                if reasons is not None:
                    self.assertEqual(reasons, view.reasons)

    def test__permissions(self):
        """The permission views list their permissions, as "one of" and "all of"."""
        self.assertEqual(
            "one of: auth.add_foo, auth.change_foo", _test_view("function-one-permission-required").permissions
        )
        self.assertEqual(
            "all of: auth.add_foo, auth.change_foo", _test_view("function-full-permissions-required").permissions
        )
        self.assertIn("; all of: ", _test_view("function-stacked-permissions-required").permissions)
        self.assertEqual("", _test_view("function-login-required").permissions)

    def test__configuration_errors(self):
        """A decorator that conflicts with the policy is listed with the first sentence of the middleware's error."""
        view = _test_view("function-allow-anonymous-access")

        self.assertEqual(ERRORS, view.access)
        self.assertEqual(
            [
                "allow_anonymous_access decorator",
                "The 'allow_anonymous_access' decorator is not supported in AdminLtePdq LOOSE mode",
            ],
            view.reasons,
        )

    def test__unavailable_sample_pages(self):
        """The access sample pages for the other policies are handled as missing pages."""
        view = _access("adminlte2_pdq:sample_decorator_allow_anonymous_access")

        self.assertEqual(UNAVAILABLE, view.access)
        self.assertEqual(["access sample page for another policy"], view.reasons)

    def test__whitelists_have_no_effect(self):
        """Under the loose policy, the whitelists don't change the access, so they aren't listed."""
        self.assertEqual(["loose policy"], _access("adminlte2_pdq:home").reasons)

    def test__admin(self):
        """The admin's pages check staff login themselves, except its login page."""
        for name in ("admin:index", "admin:auth_user_password_change"):
            with self.subTest(view=name):
                view = _access(name)

                self.assertEqual(LOGIN, view.access)
                self.assertEqual(["Django admin staff login"], view.reasons)
        self.assertEqual(ANYONE, _access("admin:login").access)

    def test__special_routes(self):
        """Static, media, favicon, and websocket routes skip the middleware's checks, and say so."""
        url = next(view_urls([path("static/app.css", lambda request: HttpResponse())]))

        view = view_access(AuthMiddleware(lambda request: HttpResponse()), url)

        self.assertEqual(ANYONE, view.access)
        self.assertEqual(["static, media, favicon, or websocket route"], view.reasons)

    def test__empty_closure_cells(self):
        """An empty closure cell, for a variable that isn't set yet, is skipped while the admin's wrapper is searched
        for."""

        def outer():
            def a_view(request):
                # later is deleted below, so the cell is empty, and ty sees it as None.
                return later(request)  # noqa: F821  # ty: ignore[not-callable]

            later = None
            del later
            return a_view

        url = next(view_urls([path("page/", outer())]))

        self.assertEqual(ANYONE, view_access(AuthMiddleware(lambda request: HttpResponse()), url).access)

    def test__redirect_view(self):
        """A RedirectView is exempt from the permission checks, and says so."""
        redirect = next(view for view in project_view_access() if view.url.route == "")

        self.assertEqual(["RedirectView"], redirect.reasons)


@override_settings(
    ADMINLTE2_USE_LOGIN_REQUIRED=True,
    ADMINLTE2_LOGIN_EXEMPT_WHITELIST=["adminlte2_pdq_tests:function-standard"],
    ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST=["/tests/class/stand"],
)
class ViewAccessLoginRequiredPolicyTestCase(SimpleTestCase):
    """Under the login required policy, views require login unless they are login whitelisted."""

    def test__access_and_reasons(self):
        """The policy and the login whitelists are listed as reasons."""
        # (URL name, access, reasons).
        cases = (
            ("function-standard", ANYONE, ["login required policy", "login whitelist"]),
            ("class-standard", ANYONE, ["login required policy", "login fuzzy whitelist"]),
            ("home-no-slash", LOGIN, ["login required policy"]),
            ("function-allow-anonymous-access", ANYONE, ["allow_anonymous_access decorator"]),
        )
        for name, access, reasons in cases:
            with self.subTest(view=name):
                view = _test_view(name)

                self.assertEqual(access, view.access)
                self.assertEqual(reasons, view.reasons)

    def test__package_login_whitelist(self):
        """The package's own login exempt routes are listed as the package's whitelist."""
        view = _access("login")

        self.assertEqual(ANYONE, view.access)
        self.assertEqual(["login required policy", "package login whitelist"], view.reasons)


@override_settings(
    ADMINLTE2_USE_STRICT_POLICY=True,
    ADMINLTE2_LOGIN_EXEMPT_WHITELIST=["adminlte2_pdq_tests:function-standard", "adminlte2_pdq_tests:class-standard"],
    ADMINLTE2_STRICT_POLICY_WHITELIST=["adminlte2_pdq_tests:class-standard", "adminlte2_pdq_tests:home-no-slash"],
    ADMINLTE2_STRICT_POLICY_FUZZY_WHITELIST=["/tests/demo-css"],
)
class ViewAccessStrictPolicyTestCase(SimpleTestCase):
    """Under the strict policy, views require permissions unless they are strict whitelisted, and login unless they
    are login whitelisted."""

    def test__access_and_reasons(self):
        """A view needs to be in both whitelists for anyone to open it."""
        # (URL name, access, reasons).
        cases = (
            ("class-standard", ANYONE, ["strict policy", "login whitelist", "strict whitelist"]),
            ("home-no-slash", LOGIN, ["strict policy", "strict whitelist"]),
            ("demo-css-no-slash", LOGIN, ["strict policy", "strict fuzzy whitelist"]),
            (
                "function-standard",
                NO_ONE,
                ["strict policy", "login whitelist", "requires permissions, but none are set"],
            ),
            ("function-allow-without-permissions", LOGIN, ["allow_without_permissions decorator"]),
            ("class-allow-anonymous-access", ANYONE, ["AllowAnonymousAccessMixin"]),
            ("class-one-permission-required-strict", PERMISSIONS, ["strict policy"]),
        )
        for name, access, reasons in cases:
            with self.subTest(view=name):
                view = _test_view(name)

                self.assertEqual(access, view.access)
                self.assertEqual(reasons, view.reasons)

    def test__package_pages(self):
        """The package's pages are in its strict whitelist, so they require login, but no permissions."""
        view = _access("adminlte2_pdq:home")

        self.assertEqual(LOGIN, view.access)
        self.assertEqual(["strict policy", "package strict whitelist"], view.reasons)

    @override_settings(ADMINLTE2_STRICT_POLICY_WHITELIST=["adminlte2_pdq_tests:function-full-permissions-required"])
    def test__whitelist_error(self):
        """A whitelist that conflicts with the view's decorator is listed with the error."""
        view = _test_view("function-full-permissions-required")

        self.assertEqual(ERRORS, view.access)
        self.assertIn("strict whitelist", view.reasons)


class ShowViewsCommandTestCase(SimpleTestCase):
    """The showviews command lists the views by access, and filters them."""

    def test__sections(self):
        """Each access level has its own section, and each view is listed once, with its full URL pattern."""
        sections = _rows_by_section()

        self.assertEqual(
            [
                "Anyone",
                "Login Required",
                "Permissions Required",
                "No One",
                "Configuration Errors",
                "Not Available Under This Policy",
            ],
            list(sections),
        )
        rows = [row for section_rows in sections.values() for row in section_rows]
        names = [name for _pattern, name, _reason in rows if name != "None"]
        self.assertEqual(len(names), len(set(names)))
        self.assertIn(
            ("tests/function/login/", "adminlte2_pdq_tests:function-login-required", "login_required decorator"),
            sections["Login Required"],
        )
        for pattern, name, _reason in rows:
            # Patterns with arguments, such as <path:object_id>, need arguments to reverse.
            if name != "None" and "<" not in pattern and "(" not in pattern:
                with self.subTest(view=name):
                    self.assertEqual(reverse(name), f"/{pattern}")

    def test__access_filter(self):
        """--access shows only the sections given."""
        sections = _rows_by_section("--access", "no-one", "--access", "errors")

        self.assertEqual(["No One", "Configuration Errors"], list(sections))

    def test__reason_filter(self):
        """--reason shows only the views whose reason contains the text, in any case."""
        sections = _rows_by_section("--reason", "MIXIN")

        reasons = [reason for rows in sections.values() for _pattern, _name, reason in rows]
        self.assertTrue(reasons)
        self.assertTrue(all("mixin" in reason.lower() for reason in reasons))

    def test__hide_admin_routes(self):
        """--hide-admin-routes leaves out the admin's URLs."""
        names = [name for rows in _rows_by_section("--hide-admin-routes").values() for _pattern, name, _reason in rows]

        self.assertFalse([name for name in names if name.startswith("admin:")])

    def _header(self, *args):
        """The column headings of showviews with the options."""
        output = StringIO()
        call_command("showviews", *args, stdout=output)
        header = next(line for line in output.getvalue().splitlines() if line.startswith("| ") and "Name" in line)
        return [cell.strip() for cell in header.strip("|").split("|")]

    def test__default_columns(self):
        """By default, the permissions, lookup strings, and default arguments aren't shown."""
        self.assertEqual(["App Name", "Url Pattern", "Url Endpoint Name", "Reason"], self._header())

    def test__display_options(self):
        """The display options add and remove columns."""
        self.assertEqual(
            ["App Name", "Url Pattern", "Permissions", "Lookup String", "Default Args"],
            self._header(
                "--hide-url-names",
                "--hide-reasons",
                "--show-permissions",
                "--show-lookup-strings",
                "--show-default-args",
            ),
        )
        self.assertEqual(["Url Endpoint Name", "Reason"], self._header("--hide-app-names", "--hide-url-patterns"))

    def test__permissions_column(self):
        """--show-permissions shows the permissions each view requires."""
        output = StringIO()
        call_command("showviews", "--show-permissions", "--access", "permissions", stdout=output)

        self.assertIn("one of: auth.add_foo, auth.change_foo", output.getvalue())

    def test__url_patterns_and_names_hidden(self):
        """Hiding both the URL patterns and the names is an error: no column would say which URL each row is."""
        with self.assertRaises(CommandError):
            call_command("showviews", "--hide-url-patterns", "--hide-url-names", stdout=StringIO())

    @override_settings(
        MIDDLEWARE=[
            entry.replace("adminlte2_pdq.middleware.AuthMiddleware", f"{__name__}.SubclassedAuthMiddleware")
            for entry in settings.MIDDLEWARE
        ]
    )
    def test__middleware_subclass(self):
        """With a subclass of AuthMiddleware in MIDDLEWARE, the views are listed, as the base class decides."""
        self.assertIn("Login Required", _rows_by_section())

    @override_settings(MIDDLEWARE=["not.a.module.Middleware", "django.middleware.common.CommonMiddleware"])
    def test__middleware_not_installed(self):
        """Without AuthMiddleware, the command says so, and lists nothing."""
        output = StringIO()
        call_command("showviews", stdout=output)

        self.assertIn("isn't in the MIDDLEWARE setting", output.getvalue())
        self.assertNotIn("Views -", output.getvalue())


class SubclassedAuthMiddleware(AuthMiddleware):
    """A project's subclass of AuthMiddleware, for test__middleware_subclass."""
