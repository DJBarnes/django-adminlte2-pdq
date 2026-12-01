"""
Tests for the sign in links that logged-out users see, in the header and the sidebar user panel.
"""

# Third-Party Imports.
from django.contrib.auth import get_user_model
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
