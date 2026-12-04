"""
Takes the docs screenshots, in Firefox (with Selenium), and saves them in a folder of docs/img/:

    template/       The templates page (docs/source/templates/templates.rst).
    configuration/  The settings pages (docs/source/configuration/).
    menu/           The menu examples and building blocks (docs/source/menu/), and the index page.
    quickstart/     The quickstart and longstart pages.
    forms/          The form settings, field properties, and error summary (docs/source/configuration/form.rst,
                    docs/source/templates/fields.rst, and docs/source/templates/forms.rst).
    admin/          The admin pages and settings (docs/source/configuration/admin.rst, docs/source/menu/admin.rst,
                    and the admin settings in docs/source/configuration/menu.rst).
    authorization/  The function view and class view tutorials (docs/source/authorization/), which share them.

The docs include each example's files as they are: the templates under docs/screenshots/templates/<example>/, and the
settings, URLs, and views under docs/screenshots/examples/. For each screenshot, the test project renders a page with
the example's templates first in the template folders, its settings, and its URLs.

Run it from the repository root, with the dev packages installed:

    uv run pytest --ds docs.screenshots.settings docs/screenshots/take_screenshots.py

The settings add the Blog app from the admin docs' examples (docs/screenshots/examples/blog/) to the test project.

Environment variables:

    DOCS_SCREENSHOT_EMAIL   The logged-in user's email, for the gravatar. Defaults to the first author's email in
                            pyproject.toml (Python 3.11+). An empty value shows the user's initials.
    FIREFOX_BINARY          The Firefox binary, if Selenium doesn't find a usable one. For the snap Firefox on Ubuntu:
                            /snap/firefox/current/usr/lib/firefox/firefox
    GECKODRIVER             The geckodriver binary, if Selenium doesn't find one. For the snap: /snap/bin/geckodriver

This isn't part of the test suite: the file name doesn't match pytest's test file patterns, so pytest only runs it
when it is named on the command line.
"""

# System Imports.
import ast
import datetime
import importlib
import io
import os
import tempfile
import textwrap
import tomllib
from pathlib import Path
from types import ModuleType

# Third-Party Imports.
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ImproperlyConfigured
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from django.urls import include, path
from PIL import Image, ImageChops
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service


# Module Variables.
SCREENSHOTS_DIR = Path(__file__).resolve().parent
REPOSITORY_DIR = SCREENSHOTS_DIR.parent.parent
IMAGE_DIR = REPOSITORY_DIR / "docs" / "img"
FILE_PREFIX = "django-adminlte2-pdq-"
EXAMPLES = "docs.screenshots.examples"
# The authorization tutorials' steps: the policy, the step, its settings modules, and its views folder.
AUTHORIZATION_STEPS = (
    ("loose", "wrong", ["loose_settings"], "loose"),
    ("loose", "correct", ["loose_settings"], "loose_fixed"),
    ("strict", "wrong", ["strict_settings"], "strict"),
    ("strict", "correct", ["strict_settings", "strict_fixed_settings"], "strict_fixed"),
)
# The date the page assets example's script shows, so its screenshot is the same on every run.
REPORT_DATE = "2026-11-25T12:00:00Z"


if "docs.screenshots.examples.blog.apps.BlogConfig" not in settings.INSTALLED_APPS:
    raise ImproperlyConfigured(
        "Run the screenshots with their settings: uv run pytest --ds docs.screenshots.settings "
        "docs/screenshots/take_screenshots.py"
    )

# The admin settings at the package's defaults. The test project turns them all on.
ADMIN_DEFAULTS = {
    "ADMINLTE2_ADMIN_INDEX_USE_APP_LIST": False,
    "ADMINLTE2_INCLUDE_ADMIN_HOME_LINK": False,
    "ADMINLTE2_INCLUDE_MAIN_NAV_ON_ADMIN_PAGES": False,
    "ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES": False,
}


def screenshot_email():
    """The email of the logged-in user in the screenshots, for the gravatar."""
    if "DOCS_SCREENSHOT_EMAIL" in os.environ:
        return os.environ["DOCS_SCREENSHOT_EMAIL"]
    with open(REPOSITORY_DIR / "pyproject.toml", "rb") as file:
        return tomllib.load(file)["project"]["authors"][0]["email"]


def templates_with(example):
    """The TEMPLATES setting, with the example's folder searched first. None for the package's own templates."""
    folders = [str(SCREENSHOTS_DIR / "templates" / example)] if example else []
    return [{**settings.TEMPLATES[0], "DIRS": folders}]


def docs_example(page, heading):
    """The Python value in the first code block under a heading of a docs page, such as a menu building block."""
    text = (REPOSITORY_DIR / "docs" / "source" / page).read_text(encoding="utf-8")
    after_heading = text[text.index(f"\n{heading}\n") :]
    lines = after_heading[after_heading.index(".. code:: python") :].split("\n")[1:]
    code = []
    for line in lines:
        if line.strip() and not line.startswith("    "):
            break
        code.append(line)
    return ast.literal_eval(textwrap.dedent("\n".join(code)).strip())


def example_settings(*modules):
    """The settings in the example settings modules, under docs/screenshots/examples/."""
    values = {}
    for module in modules:
        values.update(
            {
                name: value
                for name, value in vars(importlib.import_module(f"{EXAMPLES}.{module}")).items()
                if name.isupper()
            }
        )
    return values


def urlconf_with(urls_module):
    """A ROOT_URLCONF with an example's URLs first, then the URLs the base template and the login page need."""
    # A module, since Django caches the URL resolvers by their URL conf.
    urlconf = ModuleType(f"{EXAMPLES}.{urls_module}_root")
    urlconf.urlpatterns = [  # ty: ignore[missing-attribute]
        path("", include(f"{EXAMPLES}.{urls_module}")),
        path("", include("docs.screenshots.urls")),
    ]
    return urlconf


@override_settings(ROOT_URLCONF="docs.screenshots.urls", STATICFILES_DIRS=[str(SCREENSHOTS_DIR / "static")])
class TemplateScreenshots(StaticLiveServerTestCase):
    """Screenshots for the docs examples."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        options = webdriver.FirefoxOptions()
        options.add_argument("-headless")
        if os.environ.get("FIREFOX_BINARY"):
            options.binary_location = os.environ["FIREFOX_BINARY"]
        service = Service(os.environ["GECKODRIVER"]) if os.environ.get("GECKODRIVER") else Service()
        cls.driver = webdriver.Firefox(options=options, service=service)
        # The gravatar loads from gravatar.com. If it is slow, fail instead of waiting minutes.
        cls.driver.set_page_load_timeout(30)
        cls.driver.set_script_timeout(30)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        super().tearDownClass()

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            "david", email=screenshot_email(), password="password", first_name="David", last_name="Barnes"
        )
        # The user dropdown shows when the user joined. A fixed date keeps the screenshots the same on every run.
        self.user.date_joined = datetime.datetime(2026, 1, 15, 9, 30, tzinfo=datetime.timezone.utc)
        self.user.save()

    def log_in(self, user=None):
        """Log the browser in as the user, by default the one in the templates screenshots. None logs it out."""
        self.client.logout()
        self.client.force_login(user or self.user)
        # A cookie can only be set on a page of its site.
        self.driver.get(self.live_server_url + "/static/adminlte2_pdq/css/conflicts/conflicts.css")
        self.driver.delete_all_cookies()
        self.driver.add_cookie({"name": "sessionid", "value": self.client.cookies["sessionid"].value, "path": "/"})

    def open(self, example, url, width, height):
        """Open the page with the example's templates, in a window of the given size, and wait for its images."""
        with override_settings(TEMPLATES=templates_with(example)):
            self.driver.set_window_size(width, height)
            self.driver.get(self.live_server_url + url)
            # A screenshot of an error page is no use. The live server shows only this text for a server error.
            self.assertNotIn("A server error occurred", self.driver.page_source, f"{url} failed.")
            self.assertNotIn("Not Found", self.driver.title, f"{url} wasn't found.")
            self.driver.execute_script("return document.fonts.ready")
            # Keep the screenshots the same on every run: turn off CSS transitions, so none is caught halfway, hide the
            # text cursor, which blinks, and unfocus the field that has autofocus, so its focus color doesn't show.
            # Firefox can focus it a frame after the page loads, so wait two frames first.
            self.driver.execute_script(
                "const style = document.createElement('style');"
                "style.textContent = '*, *::before, *::after {"
                "  transition: none !important; caret-color: transparent !important;"
                "}';"
                "document.head.appendChild(style);"
                "return new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => {"
                "  document.activeElement.blur();"
                "  done();"
                "})));"
            )
            self.driver.execute_script(
                "return Promise.all([...document.images].map("
                "image => image.complete || new Promise(done => { image.onload = image.onerror = done; })))"
            )
            # Images that stylesheets set as backgrounds, such as the admin's calendar icons, load on their own.
            self.driver.execute_script(
                "const urls = new Set();"
                "for (const element of document.querySelectorAll('*')) {"
                '  for (const match of getComputedStyle(element).backgroundImage.matchAll(/url\\("([^"]+)"\\)/g)) {'
                "    urls.add(match[1]);"
                "  }"
                "}"
                "return Promise.all([...urls].map(url => new Promise(done => {"
                "  const image = new Image();"
                "  image.onload = image.onerror = done;"
                "  image.src = url;"
                "}))).then(() => null);"
            )
            # The dashboard's charts animate for up to 1.7 seconds after the page loads.
            self.driver.execute_script(
                "return new Promise(done => setTimeout(done, document.querySelector('canvas') ? 2000 : 0))"
            )

    def save(self, png, name, folder="template"):
        """Save a screenshot in a folder of docs/img/, as lossless WebP, which is less than half the size of the PNG."""
        (IMAGE_DIR / folder).mkdir(exist_ok=True)
        Image.open(io.BytesIO(png)).save(
            IMAGE_DIR / folder / f"{FILE_PREFIX}{name}.webp", lossless=True, quality=100, method=6
        )

    def run_report_script_on(self, date):
        """Run the page's reports/js/ scripts again, with the browser's clock set to the date, if the page has any."""
        self.driver.execute_script(
            "const fixed = new Date(arguments[0]).getTime();"
            "const RealDate = Date;"
            "window.Date = class extends RealDate {"
            "  constructor(...args) { super(...(args.length ? args : [fixed])); }"
            "  static now() { return fixed; }"
            "};"
            "return Promise.all([...document.querySelectorAll('script[src*=\"/reports/js/\"]')].map(old => {"
            "  const script = document.createElement('script');"
            "  script.src = old.src;"
            "  const loaded = new Promise(done => { script.onload = script.onerror = done; });"
            "  document.body.appendChild(script);"
            "  return loaded;"
            "}))",
            date,
        )

    def test__login_page(self):
        """The login page examples."""
        for example, name in (
            (None, "login-template-original"),
            ("login_no_social", "login-template-no-social"),
            ("login_github", "login-template-github"),
            ("login_more", "login-template-more"),
        ):
            with self.subTest(example=name):
                self.open(example, "/accounts/login/", 800, 620)
                self.save(self.driver.get_screenshot_as_png(), name)

    def test__page(self):
        """The page, and page stylesheets and scripts, examples."""
        self.log_in()
        for example, name in (
            ("page_before", "page-original"),
            ("page", "page-custom"),
            ("page_assets", "page-assets"),
        ):
            with self.subTest(example=name):
                self.open(example, "/reports/monthly/", 1100, 560)
                self.run_report_script_on(REPORT_DATE)
                self.save(self.driver.get_screenshot_as_png(), name)

    def test__footer(self):
        """The footer example."""
        self.log_in()
        for example, name in ((None, "footer-original"), ("footer", "footer-custom")):
            with self.subTest(example=name):
                self.open(example, "/home/", 1100, 700)
                self.save(self.driver.find_element(By.CLASS_NAME, "main-footer").screenshot_as_png, name)

    def test__user_dropdown(self):
        """The user dropdown example."""
        self.log_in()
        for example, name in ((None, "user-dropdown-original"), ("dropdown", "user-dropdown-custom")):
            with self.subTest(example=name):
                self.open(example, "/home/", 1100, 600)
                self.driver.find_element(By.CSS_SELECTOR, ".user-menu > a").click()
                self.driver.execute_script("return new Promise(done => setTimeout(done, 400))")
                menu = self.driver.find_element(By.CSS_SELECTOR, ".user-menu .dropdown-menu")
                self.save(menu.screenshot_as_png, name)

    def test__sidebar(self):
        """The sidebar user panel example: the top of the sidebar, with the logo above it."""
        self.log_in()
        for example, name in ((None, "sidebar-original"), ("sidebar", "sidebar-custom")):
            with self.subTest(example=name):
                self.open(example, "/home/", 1100, 600)
                width = self.driver.find_element(By.CLASS_NAME, "main-sidebar").size["width"]
                page = Image.open(io.BytesIO(self.driver.get_screenshot_as_png()))
                buffer = io.BytesIO()
                page.crop((0, 0, width, 360)).save(buffer, format="PNG")
                self.save(buffer.getvalue(), name)

    def test__messages(self):
        """The ADMINLTE2_GROUP_MESSAGES example: the same messages, one alert each, and grouped by level."""
        self.log_in()
        for group, name in ((False, "messages-separate"), (True, "messages-grouped")):
            with self.subTest(example=name), override_settings(ADMINLTE2_GROUP_MESSAGES=group):
                self.open(None, "/messages/", 1000, 900)
                content = self.driver.find_element(By.CSS_SELECTOR, "section.content")
                self.save(content.screenshot_as_png, name, folder="configuration")

    def test__menu(self):
        """The menu examples: a menu from settings, and one with nodes from the view's context too."""
        # The package's sample pages need permissions. A superuser sees the whole menu.
        self.user.is_superuser = True
        self.user.save()
        self.log_in()
        # The test project also shows the admin menu on every page. The examples don't.
        with override_settings(
            ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES=False, **example_settings("menu.static_settings")
        ):
            self.open(None, "/home/", 1000, 660)
            # Open the tree, to show the node inside it.
            self.driver.find_element(By.PARTIAL_LINK_TEXT, "Sample Tree").click()
            self.driver.execute_script("return new Promise(done => setTimeout(done, 600))")
            self.save(self.driver.get_screenshot_as_png(), "static-menu", folder="menu")
        with override_settings(
            ROOT_URLCONF=urlconf_with("menu.urls"),
            ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES=False,
            **example_settings("menu.dynamic_settings"),
        ):
            self.open("menu_dynamic", "/dynamic/", 1000, 500)
            self.save(self.driver.get_screenshot_as_png(), "dynamic-menu", folder="menu")

    def tutorial_users(self):
        """The users in the authorization tutorials, by the name in their screenshots' file names."""
        no_perms = get_user_model().objects.create_user("no_perms", first_name="No", last_name="Permissions")
        with_perms = get_user_model().objects.create_user("with_perms", first_name="With", last_name="Permissions")
        with_perms.user_permissions.add(
            *Permission.objects.filter(
                content_type__app_label="auth", codename__in=["add_permission", "view_permission"]
            )
        )
        superuser = get_user_model().objects.create_superuser("superuser", first_name="Super", last_name="User")
        return {"anonymous": None, "no-perms": no_perms, "with-perms": with_perms, "superuser": superuser}

    def test__authorization(self):
        """The authorization tutorials: what each user sees, before and after fixing each example's mistake.

        The function view and class view tutorials share the screenshots, so the class views must look the same.
        """
        users = self.tutorial_users()
        for policy, step, settings_modules, folder in AUTHORIZATION_STEPS:
            step_settings = example_settings(*(f"authorization.{module}" for module in settings_modules))
            for user_name, user in users.items():
                name = f"{policy}-policy-{user_name}-{step}"
                # Anonymous users can't open Home with the strict policy. Demo CSS shows whether they can open it.
                url = "/demo-css/" if policy == "strict" and user is None else "/home/"
                screenshots = {}
                for views in ("function_views", "class_views"):
                    views_settings = override_settings(
                        ROOT_URLCONF=urlconf_with(f"authorization.{views}.{folder}.urls"),
                        ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES=False,
                        **step_settings,
                    )
                    with self.subTest(example=name, views=views), views_settings:
                        if user:
                            self.log_in(user)
                        else:
                            self.driver.delete_all_cookies()
                        self.open(None, url, 1000, 520)
                        screenshots[views] = self.driver.get_screenshot_as_png()
                self.save(screenshots["function_views"], name, folder="authorization")
                function_image, class_image = (
                    Image.open(io.BytesIO(screenshots[views])).convert("RGB") for views in screenshots
                )
                self.assertIsNone(
                    ImageChops.difference(function_image, class_image).getbbox(),
                    f"{name}: the class views look different from the function views.",
                )

    def content(self):
        """The page's content section, without the header, sidebar, and footer."""
        return self.driver.find_element(By.CSS_SELECTOR, "section.content")

    def test__dark_mode(self):
        """The dark mode example: the same page with a light skin and with its dark skin."""
        self.log_in()
        for skin, name in (("skin-blue", "dark-mode-light"), ("skin-blue-dark", "dark-mode-dark")):
            with (
                self.subTest(example=name),
                override_settings(ADMINLTE2_SKIN_CLASS=skin, ADMINLTE2_SKIN_FOLLOW_BROWSER=False),
            ):
                self.open(None, "/home/", 1000, 600)
                self.save(self.driver.get_screenshot_as_png(), name, folder="configuration")

    def test__colors(self):
        """The color examples: the color classes, ADMINLTE2_CONSISTENT_COLORS, and a color added to the project."""
        self.log_in()
        self.open("colors", "/samples/color_classes/", 1000, 900)
        self.save(self.content().screenshot_as_png, "color-classes", folder="demo_css")
        for consistent, name in ((False, "consistent-colors-off"), (True, "consistent-colors-on")):
            with self.subTest(example=name), override_settings(ADMINLTE2_CONSISTENT_COLORS=consistent):
                self.open("colors", "/samples/consistent_colors/", 1000, 900)
                self.save(self.content().screenshot_as_png, name, folder="configuration")
        # The added color, as the docs make it: generated by the management command into the project's static files.
        with tempfile.TemporaryDirectory() as static_dir:
            call_command("generate_color_css", "brand", "#6610f2", output=f"{static_dir}/css/colors/brand.css")
            with override_settings(STATICFILES_DIRS=[*settings.STATICFILES_DIRS, static_dir]):
                self.open("brand_color", "/samples/color_classes/?colors=brand", 1000, 900)
                box = self.driver.find_element(By.CSS_SELECTOR, "section.content .col-xs-4")
                self.save(box.screenshot_as_png, "added-color-brand", folder="demo_css")

    def sidebar(self, below=12):
        """A screenshot of the sidebar, from the top of the page to just below its last menu entry."""
        menu = self.driver.find_element(By.CSS_SELECTOR, ".main-sidebar .sidebar-menu")
        bottom = menu.location["y"] + menu.size["height"] + below
        width = self.driver.find_element(By.CLASS_NAME, "main-sidebar").size["width"]
        page = Image.open(io.BytesIO(self.driver.get_screenshot_as_png()))
        # Below the window, the screenshot would be black. Open the page in a taller window.
        self.assertLessEqual(bottom, page.height, "The sidebar menu runs past the window.")
        buffer = io.BytesIO()
        page.crop((0, 0, width, bottom)).save(buffer, format="PNG")
        return buffer.getvalue()

    def open_trees(self):
        """Open every tree in the sidebar, to show the entries in them. AdminLTE marks an open tree active, which turns
        its arrow down."""
        self.driver.execute_script(
            "document.querySelectorAll('.sidebar-menu .treeview').forEach(tree => {"
            "  tree.classList.add('active', 'menu-open');"
            "  tree.querySelector(':scope > .treeview-menu').style.display = 'block';"
            "});"
        )

    def make_blog(self):
        """The example Blog app's posts and comments, and the admin's recent actions on them."""
        # Imported here: the module only exists with the screenshot settings.
        # ty doesn't see the objects manager that Django's model metaclass adds.
        from docs.screenshots.examples.blog.models import Comment, Post  # noqa: PLC0415

        posts = [
            Post.objects.create(  # ty: ignore[missing-attribute]
                title=title, author=self.user, published=datetime.date(2026, 11, day), is_draft=draft
            )
            for title, day, draft in (
                ("Release notes for 0.4.0", 28, True),
                ("Dark mode, step by step", 21, False),
                ("Choosing a policy", 14, False),
                ("Building the sidebar menu", 7, False),
            )
        ]
        Comment.objects.create(post=posts[1], name="Sam", body="Exactly what I needed.")  # ty: ignore[missing-attribute]
        Comment.objects.create(post=posts[2], name="Alex", body="Which policy do you use?")  # ty: ignore[missing-attribute]
        content_type = ContentType.objects.get_for_model(Post)
        for post, action in ((posts[3], ADDITION), (posts[2], ADDITION), (posts[1], CHANGE), (posts[0], ADDITION)):
            LogEntry.objects.create(
                user=self.user,
                content_type=content_type,
                object_id=str(post.pk),
                object_repr=str(post),
                action_flag=action,
                change_message="[]",
                action_time=datetime.datetime(2026, 11, post.published.day, 9, 0, tzinfo=datetime.timezone.utc),
            )

    def log_in_admin(self):
        """Log in as a superuser, with the Blog app's data."""
        self.user.is_staff = True
        self.user.is_superuser = True
        self.user.save()
        self.make_blog()
        self.log_in()

    def test__admin_pages(self):
        """The admin index, as info boxes and as Django's list, and a change list with the admin menu."""
        self.log_in_admin()
        for app_list, name in ((False, "admin-index"), (True, "admin-index-app-list")):
            with (
                self.subTest(example=name),
                override_settings(**{**ADMIN_DEFAULTS, "ADMINLTE2_ADMIN_INDEX_USE_APP_LIST": app_list}),
            ):
                self.open(None, "/admin/", 1100, 560)
                self.save(self.driver.get_screenshot_as_png(), name, folder="admin")
        with override_settings(**ADMIN_DEFAULTS):
            self.open(None, "/admin/blog/post/", 1100, 560)
            self.save(self.driver.get_screenshot_as_png(), "admin-change-list", folder="admin")

    def test__admin_sidebar(self):
        """The admin settings and icons that change the sidebar on admin pages."""
        self.log_in_admin()
        for setting, value, name in (
            ("ADMINLTE2_INCLUDE_ADMIN_HOME_LINK", False, "admin-home-link-off"),
            ("ADMINLTE2_INCLUDE_ADMIN_HOME_LINK", True, "admin-home-link-on"),
            ("ADMINLTE2_ADMIN_MENU_IN_TREE", False, "admin-menu-in-tree-off"),
            ("ADMINLTE2_ADMIN_MENU_IN_TREE", True, "admin-menu-in-tree-on"),
        ):
            with self.subTest(example=name), override_settings(**{**ADMIN_DEFAULTS, setting: value}):
                self.open(None, "/admin/blog/post/", 1100, 700)
                self.open_trees()
                self.save(self.sidebar(), name, folder="admin")
        # The icons from the example's admin.py, and the package's defaults without them.
        from adminlte2_pdq.admin_menu import AdminMenu  # noqa: PLC0415

        model_icons, app_icons = AdminMenu.model_icons, AdminMenu.app_icons
        for icons, name in (({}, "admin-icons-default"), (model_icons, "admin-icons-custom")):
            with self.subTest(example=name), override_settings(**ADMIN_DEFAULTS):
                AdminMenu.model_icons = icons
                AdminMenu.app_icons = app_icons if icons else {}
                try:
                    self.open(None, "/admin/blog/post/", 1100, 700)
                    self.open_trees()
                    self.save(self.sidebar(), name, folder="admin")
                finally:
                    AdminMenu.model_icons, AdminMenu.app_icons = model_icons, app_icons

    def test__admin_control_sidebar(self):
        """The tri-cog's control sidebar: recent activity alone, and with the settings tab."""
        self.log_in_admin()
        for tabs, name in (
            ({"SHOW_RECENT_ACTIVITY_TAB": True}, "admin-control-sidebar"),
            ({"SHOW_RECENT_ACTIVITY_TAB": True, "SHOW_SETTINGS_TAB": True}, "admin-control-sidebar-tabs"),
        ):
            with (
                self.subTest(example=name),
                override_settings(**ADMIN_DEFAULTS, ADMINLTE2_ADMIN_CONTROL_SIDEBAR_TABS=tabs),
            ):
                self.open(None, "/admin/", 1100, 560)
                self.driver.find_element(By.CSS_SELECTOR, '[data-toggle="control-sidebar"]').click()
                self.driver.execute_script("return new Promise(done => setTimeout(done, 400))")
                self.save(self.driver.get_screenshot_as_png(), name, folder="admin")

    def test__admin_nav_settings(self):
        """The settings that show the admin menu on main pages, and the main menu on admin pages."""
        self.log_in_admin()
        for setting, url, name in (
            ("ADMINLTE2_INCLUDE_ADMIN_NAV_ON_MAIN_PAGES", "/home/", "admin-nav-on-main-pages"),
            ("ADMINLTE2_INCLUDE_MAIN_NAV_ON_ADMIN_PAGES", "/admin/blog/post/", "main-nav-on-admin-pages"),
        ):
            for value in (False, True):
                example = f"{name}-{'on' if value else 'off'}"
                with self.subTest(example=example), override_settings(**{**ADMIN_DEFAULTS, setting: value}):
                    self.open(None, url, 1100, 1300)
                    self.save(self.sidebar(), example, folder="admin")

    def form_box(self, name):
        """A screenshot of the box with the example form of that name."""
        return self.driver.find_element(By.ID, f"form-{name}").screenshot_as_png

    def test__forms(self):
        """The form examples: the field properties, the date and time widgets, required fields, and the error
        summary."""
        self.log_in()
        self.open("forms", "/forms/fields/", 1100, 900)
        # The phone field shows its mask while someone types in it.
        self.driver.find_element(By.CSS_SELECTOR, "#form-PhoneForm input").send_keys("555")
        for form, name in (
            ("PhoneForm", "field-phone"),
            ("RangeForm", "field-range"),
            ("ColorForm", "field-color"),
            ("RangeDatalistForm", "field-range-datalist"),
        ):
            with self.subTest(example=name):
                self.save(self.form_box(form), name, folder="forms")
        for widgets, name in (
            ({}, "widgets-native"),
            (
                {
                    "ADMINLTE2_DATETIME_WIDGET": "jquery",
                    "ADMINLTE2_DATE_WIDGET": "jquery",
                    "ADMINLTE2_TIME_WIDGET": "jquery",
                },
                "widgets-jquery",
            ),
            ({"ADMINLTE2_DATE_WIDGET": "bootstrap"}, "widgets-date-bootstrap"),
        ):
            with self.subTest(example=name), override_settings(**widgets):
                self.open("forms", "/forms/widgets/", 1100, 700)
                self.save(self.form_box("EventForm"), name, folder="forms")
        for required, name in (
            ({}, "required-default"),
            ({"ADMINLTE2_BOLD_REQUIRED_FIELDS": False}, "required-no-bold"),
            ({"ADMINLTE2_ASTERISK_REQUIRED_FIELDS": False}, "required-no-asterisk"),
        ):
            with self.subTest(example=name), override_settings(**required):
                self.open("forms", "/forms/required/", 1100, 700)
                self.save(self.form_box("ProfileForm"), name, folder="forms")
        for url, name in (
            ("/forms/errors/", "errors-default"),
            ("/forms/errors/?summary=all", "errors-all-in-summary"),
        ):
            with self.subTest(example=name):
                self.open("forms", url, 1100, 900)
                self.save(self.content().screenshot_as_png, name, folder="forms")

    def test__menu_building_blocks(self):
        """The menu building blocks, from the examples on docs/source/menu/building_blocks.rst, in the sidebar."""
        self.user.is_superuser = True
        self.user.save()
        self.log_in()
        page = "menu/building_blocks.rst"
        section = docs_example(page, "Section Example")
        separator = docs_example(page, "Separator Example")
        tree = docs_example(page, "Tree Example")
        for menu, name in (
            ([section], "menu-section"),
            ([section, separator, {"text": "Samples", "nodes": [tree]}], "menu-separator"),
            ([{"text": "Samples", "nodes": [tree]}], "menu-tree"),
            (
                [{"text": "Samples", "nodes": [docs_example(page, "Tree Example with sub-tree and a Node")]}],
                "menu-tree-subtree",
            ),
        ):
            with self.subTest(example=name), override_settings(**ADMIN_DEFAULTS, ADMINLTE2_MENU=menu):
                self.open(None, "/home/", 1100, 700)
                self.open_trees()
                self.save(self.sidebar(), name, folder="menu")

    def test__quickstart(self):
        """What the quickstart's last step shows: the root URL, logged out, with the package's default settings."""
        self.driver.get(self.live_server_url + "/static/adminlte2_pdq/css/conflicts/conflicts.css")
        self.driver.delete_all_cookies()
        with override_settings(**ADMIN_DEFAULTS):
            self.open(None, "/", 1100, 620)
            self.save(self.driver.get_screenshot_as_png(), "quickstart-home", folder="quickstart")

    def test__sign_in(self):
        """The sign in links example: the top of a page for a logged-out user, before and after the change."""
        self.driver.get(self.live_server_url + "/static/adminlte2_pdq/css/conflicts/conflicts.css")
        self.driver.delete_all_cookies()
        for example, name in ((None, "sign-in-original"), ("sign_in", "sign-in-custom")):
            with self.subTest(example=name), override_settings(**ADMIN_DEFAULTS):
                self.open(example, "/home/", 1100, 600)
                page = Image.open(io.BytesIO(self.driver.get_screenshot_as_png()))
                buffer = io.BytesIO()
                page.crop((0, 0, page.width, 170)).save(buffer, format="PNG")
                self.save(buffer.getvalue(), name)

    def test__sample_pages(self):
        """The Login Required decorator sample page, under the loose policy."""
        self.log_in()
        with override_settings(**ADMIN_DEFAULTS):
            self.open(None, "/sample/decorator/login-required/", 1100, 800)
            self.save(self.content().screenshot_as_png, "sample-login-required", folder="authorization")

    def test__user_menu(self):
        """The example that removes the user menu from the header: the top of the page, before and after."""
        self.log_in()
        for example, name in ((None, "header-original"), ("no_user_menu", "header-no-user-menu")):
            with self.subTest(example=name), override_settings(**ADMIN_DEFAULTS):
                self.open(example, "/home/", 1100, 600)
                header = self.driver.find_element(By.CLASS_NAME, "main-header")
                self.save(header.screenshot_as_png, name)
