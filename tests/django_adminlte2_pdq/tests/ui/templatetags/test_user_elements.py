"""
Tests for the header and sidebar elements for users: the sign in links that logged-out users see, and the blocks
that remove the user menu.
"""

# Third-Party Imports.
from django.contrib.auth import get_user_model
from django.template import Context, Template
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

# Internal Imports.
from adminlte2_pdq.templatetags import adminlte_tags


# Module Variables.
HEADER_LINK = '<li class="sign-in">'
SIDEBAR_GUEST = "<p>Guest</p>"


class SignInUrlTestCase(TestCase):
    """Tests for the get_sign_in_url template tag."""

    def sign_in_url(self, path="/demo-css/?page=2"):
        """The tag's URL on a page at the path."""
        return adminlte_tags.get_sign_in_url({"request": RequestFactory().get(path)})

    def test__comes_back_to_the_page(self):
        """The login page, with the current page and its query string as next."""
        self.assertEqual("/accounts/login/?next=/demo-css/%3Fpage%3D2", self.sign_in_url())

    @override_settings(ADMINLTE2_USE_LOGIN_NEXT=False)
    def test__without_login_next(self):
        """With ADMINLTE2_USE_LOGIN_NEXT False, the login page without next."""
        self.assertEqual("/accounts/login/", self.sign_in_url())

    def test__without_a_request(self):
        """Without a request in the context, the login page without next."""
        self.assertEqual("/accounts/login/", adminlte_tags.get_sign_in_url({}))

    def test__login_url_forms(self):
        """LOGIN_URL can be a path, a route name, or another site's URL."""
        for login_url, expected in (
            ("/accounts/login/", "/accounts/login/?next=/demo-css/%3Fpage%3D2"),
            ("login", "/accounts/login/?next=/demo-css/%3Fpage%3D2"),
            ("https://sso.example.com/login", "https://sso.example.com/login?next=/demo-css/%3Fpage%3D2"),
        ):
            with self.subTest(login_url=login_url), override_settings(LOGIN_URL=login_url):
                self.assertEqual(expected, self.sign_in_url())

    def test__missing_login_page(self):
        """Empty when LOGIN_URL is a route name or path that the project's URLs don't have."""
        for login_url in ("no_such_route", "/no/such/page/"):
            with self.subTest(login_url=login_url), override_settings(LOGIN_URL=login_url):
                self.assertEqual("", self.sign_in_url())


class SignInLinksTestCase(TestCase):
    """The sign in links on a page, in the header and in the sidebar user panel."""

    def test__logged_out(self):
        """Logged-out users see a sign in link in the header, and "Guest" with a sign in link in the sidebar."""
        response = self.client.get(reverse("adminlte2_pdq:demo-css"))

        self.assertContains(response, HEADER_LINK)
        self.assertContains(response, SIDEBAR_GUEST)
        self.assertContains(response, 'href="/accounts/login/?next=/demo-css/"', count=2)

    def test__logged_in(self):
        """Logged-in users see their user menu and name instead."""
        self.client.force_login(get_user_model().objects.create_user("sam", first_name="Sam"))
        response = self.client.get(reverse("adminlte2_pdq:demo-css"))

        self.assertNotContains(response, HEADER_LINK)
        self.assertNotContains(response, SIDEBAR_GUEST)
        self.assertContains(response, "<p>Sam</p>")

    @override_settings(LOGIN_URL="/no/such/page/")
    def test__without_a_login_page(self):
        """Without a login page, there's no sign in link, and the sidebar still names the user as a guest."""
        response = self.client.get(reverse("adminlte2_pdq:demo-css"))

        self.assertNotContains(response, HEADER_LINK)
        self.assertNotContains(response, "fa-sign-in")
        self.assertContains(response, SIDEBAR_GUEST)


class UserMenuBlocksTestCase(TestCase):
    """The header's user menu can be removed with one block, leaving the rest of the header."""

    def render_header(self, template_code, user):
        """Render a header template, for a request by the user."""
        request = RequestFactory().get("/")
        request.user = user
        return Template(template_code).render(Context({"request": request}))

    def test__user_menu_wrapper_removes_the_user_menu(self):
        """An empty user_menu_wrapper block removes the user menu, its picture, name, and dropdown, with its list
        item, and keeps the rest of the header."""
        user = get_user_model().objects.create_user("sam", first_name="Sam")
        default = self.render_header('{% include "adminlte2/partials/_main_header.html" %}', user)
        removed = self.render_header(
            '{% extends "adminlte2/partials/_main_header.html" %}'
            "{% block user_menu_wrapper %}{% endblock user_menu_wrapper %}",
            user,
        )

        self.assertIn('<li class="dropdown user user-menu">', default)
        self.assertNotIn("user-menu", removed)
        self.assertNotIn("Sign out", removed)
        self.assertIn('class="navbar-custom-menu"', removed)
        self.assertIn('class="logo"', removed)
