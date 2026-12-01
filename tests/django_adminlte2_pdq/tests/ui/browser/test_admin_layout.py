"""
Browser tests for the Django admin pages' layout, which the package's CSS restyles on top of Django's admin CSS.

Django's admin CSS and templates change between versions: Django 6.0 and 6.1 broke the package's admin pages without
any HTML change the other tests would see. These tests open admin pages in Firefox and check where things are and how
they're drawn, not their pixels, so fonts and browser versions don't change the result. CI runs them on each Django
version.

They run only when ADMINLTE2_BROWSER_TESTS is set, since they need Firefox and geckodriver. FIREFOX_BINARY and
GECKODRIVER set the binaries when Selenium doesn't find usable ones (see .github/CONTRIBUTING.md).
"""

# System Imports.
import os
from unittest import SkipTest

# Third-Party Imports.
from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase


class AdminLayoutTestCase(StaticLiveServerTestCase):
    """The admin's change list and change form are laid out and drawn as the package intends."""

    @classmethod
    def setUpClass(cls):
        if not os.environ.get("ADMINLTE2_BROWSER_TESTS"):
            raise SkipTest("Set ADMINLTE2_BROWSER_TESTS to run the browser tests.")
        try:
            # Imported here: Selenium is only installed with the test extras on Python 3.10 and later.
            from selenium import webdriver  # noqa: PLC0415
            from selenium.webdriver.firefox.service import Service  # noqa: PLC0415
        except ImportError as error:
            raise SkipTest("The browser tests need Selenium.") from error
        super().setUpClass()
        options = webdriver.FirefoxOptions()
        options.add_argument("-headless")
        if os.environ.get("FIREFOX_BINARY"):
            options.binary_location = os.environ["FIREFOX_BINARY"]
        service = Service(os.environ["GECKODRIVER"]) if os.environ.get("GECKODRIVER") else Service()
        cls.driver = webdriver.Firefox(options=options, service=service)
        cls.driver.set_window_size(1200, 900)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        super().tearDownClass()

    def setUp(self):
        self.user = get_user_model().objects.create_superuser("admin", password="password", first_name="Ada")
        self.client.force_login(self.user)
        # A cookie can only be set on a page of its site.
        self.driver.get(self.live_server_url + "/static/adminlte2_pdq/css/conflicts/conflicts.css")
        self.driver.delete_all_cookies()
        self.driver.add_cookie({"name": "sessionid", "value": self.client.cookies["sessionid"].value, "path": "/"})

    def open(self, path):
        """Open an admin page."""
        self.driver.get(self.live_server_url + path)
        self.assertNotIn("Server Error", self.driver.page_source)

    def rect(self, selector):
        """The position and size of the first element that matches the CSS selector."""
        return self.driver.execute_script(
            "const rect = document.querySelector(arguments[0]).getBoundingClientRect();"
            "return {left: rect.left, right: rect.right, top: rect.top, width: rect.width};",
            selector,
        )

    def test__change_list_filters_beside_results(self):
        """The filters are to the right of the results, and the search spans the results' column."""
        self.open("/admin/auth/user/")

        results = self.rect("#result_list")
        filters = self.rect("#changelist-filter")
        self.assertGreaterEqual(filters["left"], results["right"] - 1, "The filters aren't beside the results.")
        container = self.rect("#changelist .changelist-form-container")
        self.assertGreaterEqual(self.rect("#toolbar")["width"], container["width"] * 0.9, "The search is too narrow.")

    def test__links_not_underlined(self):
        """Links in the admin's content and sidebar aren't underlined, as on the package's other pages."""
        self.open("/admin/auth/user/")

        underlined = self.driver.execute_script(
            "return [...document.querySelectorAll("
            "  '#result_list a, #changelist-filter a, .breadcrumb a, .sidebar-menu a, .object-tools a'"
            ")].filter(link => getComputedStyle(link).textDecorationLine.includes('underline'))"
            ".map(link => link.textContent.trim());"
        )
        self.assertEqual([], underlined)

    def test__object_tools_on_the_right(self):
        """The add button on the change list, and the history button on the change form, are on the right."""
        for path in ("/admin/auth/user/", f"/admin/auth/user/{self.user.pk}/change/"):
            with self.subTest(path=path):
                self.open(path)
                tools = self.rect(".object-tools a")
                content = self.rect("section.content")
                self.assertGreater(tools["left"], content["left"] + content["width"] / 2)
                self.assertGreater(tools["right"], content["right"] - 40)

    def test__checkboxes_visible(self):
        """Every checkbox on the change form is drawn inside its form row."""
        self.open(f"/admin/auth/user/{self.user.pk}/change/")

        hidden = self.driver.execute_script(
            "return [...document.querySelectorAll('.form-row input[type=checkbox]')].filter(box => {"
            "  const rect = box.getBoundingClientRect();"
            "  const row = box.closest('.form-row').getBoundingClientRect();"
            "  return rect.width === 0 || rect.left < row.left;"
            "}).map(box => box.name);"
        )
        self.assertEqual([], hidden)
