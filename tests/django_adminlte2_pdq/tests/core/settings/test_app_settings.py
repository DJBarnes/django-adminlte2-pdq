"""
Tests for the package's settings (adminlte2_pdq.app_settings), and the deprecated constants module.
"""

# System Imports.
import re
import textwrap
import warnings
from pathlib import Path

# Third-Party Imports.
from django.apps import apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings

# Internal Imports.
import adminlte2_pdq
from adminlte2_pdq import urls as package_urls
from adminlte2_pdq.app_settings import PACKAGE_PAGE_ROUTES, AppSettings, Setting, app_settings
from adminlte2_pdq.view_access import view_urls


# Module Variables.
CONFIGURATION_DOCS = Path(adminlte2_pdq.__file__).resolve().parent.parent / "docs" / "source" / "configuration"

# Each policy setup, its settings, and the expected strict_policy and login_required.
POLICIES = {
    "loose": ({}, False, False),
    "login required": ({"ADMINLTE2_USE_LOGIN_REQUIRED": True}, False, True),
    "strict": ({"ADMINLTE2_USE_STRICT_POLICY": True}, True, True),
    "strict, with login required off": (
        {"ADMINLTE2_USE_STRICT_POLICY": True, "ADMINLTE2_USE_LOGIN_REQUIRED": False},
        True,
        True,
    ),
}


class PolicyTestCase(SimpleTestCase):
    """strict_policy and login_required, and the check that each whitelist is used with its policy."""

    def test__policies(self):
        """The strict policy implies login required."""
        for name, (policy, strict_policy, login_required) in POLICIES.items():
            with self.subTest(policy=name), override_settings(**policy):
                self.assertEqual(strict_policy, app_settings.strict_policy)
                self.assertEqual(login_required, app_settings.login_required)

    def test__strict_whitelists_outside_strict_policy(self):
        """The exact and fuzzy permission whitelists raise ImproperlyConfigured outside of the strict policy."""
        for whitelist in ("ADMINLTE2_STRICT_POLICY_WHITELIST", "ADMINLTE2_STRICT_POLICY_FUZZY_WHITELIST"):
            for policy in ({}, {"ADMINLTE2_USE_LOGIN_REQUIRED": True}):
                with (
                    self.subTest(whitelist=whitelist, policy=policy),
                    override_settings(**policy, **{whitelist: ["/foobar/"]}),
                ):
                    for value in ("strict_policy", "login_required"):
                        with self.assertRaisesMessage(
                            ImproperlyConfigured, f"Can't use {whitelist} outside of STRICT_POLICY = True."
                        ):
                            getattr(app_settings, value)

    def test__login_whitelists_outside_login_required(self):
        """The exact and fuzzy login whitelists raise ImproperlyConfigured outside of login required."""
        for whitelist in ("ADMINLTE2_LOGIN_EXEMPT_WHITELIST", "ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST"):
            with self.subTest(whitelist=whitelist), override_settings(**{whitelist: ["/foobar/"]}):
                with self.assertRaisesMessage(
                    ImproperlyConfigured, f"Can't use {whitelist} outside of LOGIN_REQUIRED = True."
                ):
                    app_settings.check_policy()

    def test__whitelists_in_their_policy(self):
        """Each whitelist can be set under its own policy, and an empty whitelist under any policy."""
        cases = {
            "permission whitelists, strict": (
                {"ADMINLTE2_USE_STRICT_POLICY": True},
                {"ADMINLTE2_STRICT_POLICY_WHITELIST": ["/a/"], "ADMINLTE2_STRICT_POLICY_FUZZY_WHITELIST": ["/b/"]},
            ),
            "login whitelists, login required": (
                {"ADMINLTE2_USE_LOGIN_REQUIRED": True},
                {"ADMINLTE2_LOGIN_EXEMPT_WHITELIST": ["/a/"], "ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST": ["/b/"]},
            ),
            "login whitelists, strict": (
                {"ADMINLTE2_USE_STRICT_POLICY": True},
                {"ADMINLTE2_LOGIN_EXEMPT_WHITELIST": ["/a/"], "ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST": ["/b/"]},
            ),
            "empty whitelists, loose": (
                {},
                {
                    "ADMINLTE2_STRICT_POLICY_WHITELIST": (),
                    "ADMINLTE2_STRICT_POLICY_FUZZY_WHITELIST": [],
                    "ADMINLTE2_LOGIN_EXEMPT_WHITELIST": (),
                    "ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST": [],
                },
            ),
        }
        for name, (policy, whitelists) in cases.items():
            with self.subTest(setup=name), override_settings(**policy, **whitelists):
                app_settings.check_policy()

    @override_settings(ADMINLTE2_STRICT_POLICY_WHITELIST=["/foobar/"])
    def test__checked_at_startup(self):
        """A whitelist used without its policy stops the project from starting."""
        with self.assertRaisesMessage(
            ImproperlyConfigured, "Can't use ADMINLTE2_STRICT_POLICY_WHITELIST outside of STRICT_POLICY = True."
        ):
            apps.get_app_config("adminlte2_pdq").ready()


class SettingTestCase(SimpleTestCase):
    """Settings are read each time they are used."""

    def test__override_settings(self):
        """override_settings changes a setting, and the default comes back afterwards."""
        self.assertEqual("adminlte2_pdq:home", app_settings.HOME_ROUTE)
        with override_settings(ADMINLTE2_HOME_ROUTE="my_home"):
            self.assertEqual("my_home", app_settings.HOME_ROUTE)
        self.assertEqual("adminlte2_pdq:home", app_settings.HOME_ROUTE)

    def test__default_is_a_copy(self):
        """Changing a default list or dict doesn't change the default."""
        app_settings.ADMIN_CONTROL_SIDEBAR_TABS["SHOW_SETTINGS_TAB"] = True
        app_settings.LOGIN_EXEMPT_WHITELIST.append("changed")

        self.assertEqual({}, app_settings.ADMIN_CONTROL_SIDEBAR_TABS)
        self.assertEqual([], app_settings.LOGIN_EXEMPT_WHITELIST)

    def test__class_attribute(self):
        """On the class, the attribute is the Setting itself, with its Django setting name."""
        self.assertIsInstance(AppSettings.HOME_ROUTE, Setting)
        self.assertEqual("ADMINLTE2_HOME_ROUTE", AppSettings.HOME_ROUTE.setting_name)

    @override_settings(ADMINLTE2_REGISTER_ROUTE="new")
    def test__renamed__new_name(self):
        """A renamed setting uses its new name."""
        self.assertEqual("new", app_settings.REGISTER_ROUTE)

    @override_settings(REGISTER_ROUTE="old")
    def test__renamed__old_name_warns(self):
        """A renamed setting's old name still works, with a deprecation warning that names the new setting."""
        with self.assertWarnsMessage(DeprecationWarning, "Rename it to ADMINLTE2_REGISTER_ROUTE"):
            self.assertEqual("old", app_settings.REGISTER_ROUTE)

    @override_settings(ADMINLTE2_REGISTER_ROUTE="new", REGISTER_ROUTE="old")
    def test__renamed__new_name_wins(self):
        """When both names are set, the new name is used."""
        self.assertEqual("new", app_settings.REGISTER_ROUTE)

    def test__renamed__default(self):
        """With neither name set, the default is used."""
        self.assertEqual("adminlte2_pdq:register", app_settings.REGISTER_ROUTE)

    def test__renamed__serve_fuzzy_whitelists(self):
        """The 403 and 404 fuzzy whitelists' old names, with STRICT_POLICY in them, still work, with a deprecation
        warning. The new name wins when both are set."""
        for code in ("403", "404"):
            new, old = (
                f"ADMINLTE2_SERVE_{code}_FUZZY_WHITELIST",
                f"ADMINLTE2_STRICT_POLICY_SERVE_{code}_FUZZY_WHITELIST",
            )
            attribute = f"SERVE_{code}_FUZZY_WHITELIST"
            with self.subTest(setting=new):
                with override_settings(**{old: ["/old/"]}):
                    # Only the old name is set: the test project sets the new name for the 404 whitelist.
                    if hasattr(settings, new):
                        delattr(settings, new)
                    with self.assertWarnsMessage(DeprecationWarning, f"Rename it to {new}"):
                        self.assertEqual(("/old/",), getattr(app_settings, attribute))
                with override_settings(**{old: ["/old/"], new: ["/new/"]}):
                    self.assertEqual(("/new/",), getattr(app_settings, attribute))

    @override_settings(ADMINLTE2_RESPONSE_404_DEBUG_MESSAGE="  Not here.  ")
    def test__message_is_stripped(self):
        """Message settings don't keep surrounding whitespace."""
        self.assertEqual("Not here.", app_settings.RESPONSE_404_DEBUG_MESSAGE)

    @override_settings(ADMINLTE2_LOGIN_EXEMPT_FUZZY_WHITELIST=["/a/"], ADMINLTE2_USE_LOGIN_REQUIRED=True)
    def test__fuzzy_whitelist_is_a_tuple(self):
        """Fuzzy whitelists are tuples, for str.startswith()."""
        self.assertEqual(("/a/",), app_settings.LOGIN_EXEMPT_FUZZY_WHITELIST)

    def test__consistent_colors(self):
        """ADMINLTE2_CONSISTENT_COLORS is the parts to load, in their load order: all of them for True, none for
        False."""
        for value, expected in (
            (False, ()),
            (True, ("backgrounds", "tables", "buttons", "default")),
            (["default", "tables"], ("tables", "default")),
            ({"buttons"}, ("buttons",)),
            ([], ()),
        ):
            with self.subTest(value=value), override_settings(ADMINLTE2_CONSISTENT_COLORS=value):
                self.assertEqual(expected, app_settings.CONSISTENT_COLORS)

    def test__consistent_colors_errors(self):
        """An unknown part, a single string, or another type is an error that names the parts."""
        for value in (["tables", "borders"], "tables", 1):
            with self.subTest(value=value), override_settings(ADMINLTE2_CONSISTENT_COLORS=value):
                with self.assertRaisesRegex(ImproperlyConfigured, "backgrounds.*tables.*buttons.*default"):
                    app_settings.CONSISTENT_COLORS  # noqa: B018

    @override_settings(ADMINLTE2_CONSISTENT_COLORS=["borders"])
    def test__consistent_colors_checked_at_startup(self):
        """An unknown consistent colors part stops the project from starting."""
        with self.assertRaisesMessage(ImproperlyConfigured, "unknown parts ['borders']"):
            apps.get_app_config("adminlte2_pdq").ready()

    @override_settings(MEDIA_URL="/files/", STATIC_URL="/assets/", LOGIN_URL="/sign-in/")
    def test__django_settings(self):
        """The routes from Django's own settings."""
        self.assertEqual("/files/", app_settings.media_url)
        self.assertEqual("/assets/", app_settings.static_url)
        self.assertEqual("/sign-in/", app_settings.login_url)


class WhitelistsTestCase(SimpleTestCase):
    """The full whitelists, with the package's own routes."""

    PACKAGE_LOGIN_EXEMPT_ROUTES = [
        "/accounts/login/",
        "/accounts/logout/",
        "password_reset",
        "password_reset_done",
        "password_reset_confirm",
        "password_reset_complete",
        "adminlte2_pdq:register",
    ]

    def test__login_exempt_whitelist(self):
        """The login, logout, password reset, and register routes don't require login."""
        self.assertEqual(
            self.PACKAGE_LOGIN_EXEMPT_ROUTES, [str(route) for route in app_settings.login_exempt_whitelist]
        )

    def test__strict_policy_whitelist(self):
        """The home and password change routes, the package's pages, and the package's login exempt routes don't
        require permissions."""
        self.assertEqual(
            ["adminlte2_pdq:home", "password_change", "password_change_done"]
            + PACKAGE_PAGE_ROUTES
            + self.PACKAGE_LOGIN_EXEMPT_ROUTES,
            [str(route) for route in app_settings.strict_policy_whitelist],
        )

    @override_settings(
        ADMINLTE2_USE_STRICT_POLICY=True,
        ADMINLTE2_LOGIN_EXEMPT_WHITELIST=["login_route"],
        ADMINLTE2_STRICT_POLICY_WHITELIST=["strict_route"],
    )
    def test__project_routes(self):
        """The project's routes are added to the package's. Its login exempt routes still need permissions."""
        self.assertEqual("login_route", app_settings.login_exempt_whitelist[-1])
        self.assertEqual("strict_route", app_settings.strict_policy_whitelist[-1])
        self.assertNotIn("login_route", app_settings.strict_policy_whitelist)

    @override_settings(ADMINLTE2_HOME_ROUTE="my_home", ADMINLTE2_REGISTER_ROUTE="my_register")
    def test__follows_route_settings(self):
        """The whitelists follow the route settings."""
        self.assertIn("my_register", app_settings.login_exempt_whitelist)
        self.assertEqual(["my_home", "my_register"], [r for r in app_settings.strict_policy_whitelist if "my_" in r])

    def test__package_pages(self):
        """The package's pages are the sample form, Sample1, Sample2, and every demo CSS page."""
        demo_routes = {
            f"adminlte2_pdq:{match.url_name}"
            for match in (url.match for url in view_urls(package_urls.urlpatterns))
            if match.url_name and match.url_name.startswith("demo-css")
        }

        self.assertEqual(15, len(demo_routes))
        self.assertEqual(
            {"adminlte2_pdq:sample_form", "adminlte2_pdq:sample1", "adminlte2_pdq:sample2"} | demo_routes,
            set(PACKAGE_PAGE_ROUTES),
        )
        self.assertEqual(len(PACKAGE_PAGE_ROUTES), len(set(PACKAGE_PAGE_ROUTES)))


class DocumentedSettingsTestCase(SimpleTestCase):
    """Every setting is documented in docs/source/configuration/, and every setting documented there exists."""

    def test__settings_are_documented(self):
        """Each ``ADMINLTE2_*`` heading in the configuration docs is a setting, and each setting has a heading."""
        heading = re.compile(r"^(ADMINLTE2_[A-Z0-9_]+)\n[-=^~]{3,}$", re.M)
        documented = {
            name for page in CONFIGURATION_DOCS.glob("*.rst") for name in heading.findall(page.read_text("utf-8"))
        }
        setting_names = {value.setting_name for value in vars(AppSettings).values() if isinstance(value, Setting)}

        self.assertTrue(documented, f"No settings found in {CONFIGURATION_DOCS}.")
        self.assertEqual(set(), setting_names - documented, "These settings aren't documented.")
        self.assertEqual(set(), documented - setting_names, "These documented settings don't exist.")


def python_examples(page):
    """Yield (line number, code) for each Python example on a docs page: the literal blocks after a paragraph that ends
    with "::", such as "Example::", and the ``.. code:: python`` blocks. Blocks in other languages are skipped."""
    lines = page.read_text(encoding="utf-8").split("\n")
    for number, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(".. code::"):
            if stripped != ".. code:: python":
                continue
        elif not stripped.endswith("::") or stripped.startswith(".."):
            continue
        indent = len(line) - len(line.lstrip())
        block = []
        for following in lines[number + 1 :]:
            if following.strip() and len(following) - len(following.lstrip()) <= indent:
                break
            block.append(following)
        code = textwrap.dedent("\n".join(block)).strip()
        # A directive's options, such as ":name:", come before its code.
        code = "\n".join(line for line in code.split("\n") if not line.startswith(":")).strip()
        if code:
            yield number + 1, code


class DocumentedExamplesTestCase(SimpleTestCase):
    """The settings examples in the configuration docs work when copied into settings.py."""

    # The type of each setting whose default doesn't show it: None means "worked out", and LOGOUT_URL's default is lazy.
    # CONSISTENT_COLORS is True, False, or a list of parts.
    TYPES = {
        "MENU": (list,),
        "SKIN_CLASS_LIGHT": (str,),
        "SKIN_CLASS_DARK": (str,),
        "LOGOUT_URL": (str,),
        "CONSISTENT_COLORS": (bool, list, tuple),
    }

    def test__examples(self):
        """Each Python example on the configuration pages runs, and gives each setting a value of the setting's type.
        A list or dict isn't empty, so the example shows what to put in it, and the example's settings pass the policy
        check. Placeholders such as ``{True|False}``, which is valid Python but a set, fail."""
        examples = [
            (page, number, code) for page in CONFIGURATION_DOCS.glob("*.rst") for number, code in python_examples(page)
        ]
        self.assertGreater(len(examples), 40, "Expected the settings examples to be found.")
        setting_types = {
            value.setting_name: self.TYPES.get(name) or self._type_of(value.default)
            for name, value in vars(AppSettings).items()
            if isinstance(value, Setting)
        }
        for page, number, code in examples:
            with self.subTest(example=f"{page.name}:{number}"):
                namespace = {}
                exec(compile(code, f"<{page.name}:{number}>", "exec"), namespace)  # noqa: S102
                for name, value in namespace.items():
                    if name not in setting_types:
                        continue
                    self.assertIsInstance(value, setting_types[name], f"{name} has the wrong type.")
                    if isinstance(value, (list, tuple, dict)):
                        self.assertTrue(value, f"{name} is empty.")
                    if name == "ADMINLTE2_ADMIN_CONTROL_SIDEBAR_TABS":
                        for tab, shown in value.items():
                            self.assertIsInstance(shown, bool, f"{name}['{tab}'] has the wrong type.")
                # The example's settings are a valid configuration, such as a whitelist shown with its policy.
                example_settings = {name: value for name, value in namespace.items() if name in setting_types}
                with override_settings(**example_settings):
                    app_settings.check_policy()
                    # Reading each setting runs its conversion, which checks values such as consistent colors parts.
                    for name in example_settings:
                        getattr(app_settings, name[len("ADMINLTE2_") :])

    @staticmethod
    def _type_of(default):
        """The types a setting accepts, from its default. Lists and tuples are interchangeable, and any string works
        where the default is a string type such as SafeString."""
        if isinstance(default, (list, tuple)):
            return (list, tuple)
        if isinstance(default, str):
            return (str,)
        return (type(default),)


class SettingsReadThroughAppSettingsTestCase(SimpleTestCase):
    """Only app_settings reads the package's settings, so every setting is read when it is used."""

    def test__no_direct_reads(self):
        """No other module reads an ADMINLTE2_* setting from django.conf.settings, in any form."""
        direct_read = re.compile(r"""settings\s*\.\s*ADMINLTE2_|(?:get|has)attr\(\s*settings\s*,\s*["']ADMINLTE2_""")
        package_dir = Path(adminlte2_pdq.__file__).resolve().parent
        modules = [path for path in package_dir.rglob("*.py") if path.name != "app_settings.py"]
        self.assertTrue(modules)
        for module in modules:
            with self.subTest(module=str(module.relative_to(package_dir))):
                self.assertIsNone(direct_read.search(module.read_text(encoding="utf-8")))


class DeprecatedConstantsTestCase(SimpleTestCase):
    """adminlte2_pdq.constants still works, with a DeprecationWarning, and returns the current values."""

    @override_settings(ADMINLTE2_HOME_ROUTE="my_home", ADMINLTE2_USE_STRICT_POLICY=True)
    def test__current_values(self):
        """Each constant reads the current setting, and warns with its replacement."""
        cases = {
            "HOME_ROUTE": ("my_home", "app_settings.HOME_ROUTE"),
            "STRICT_POLICY": (True, "app_settings.strict_policy"),
            "LOGIN_REQUIRED": (True, "app_settings.login_required"),
            "PACKAGE_PAGE_ROUTES": (PACKAGE_PAGE_ROUTES, "adminlte2_pdq.app_settings.PACKAGE_PAGE_ROUTES"),
        }
        for module_name in ("constants", "constants.general_constants", "constants.route_and_policy_constants"):
            module = __import__(f"adminlte2_pdq.{module_name}", fromlist=["_"])
            for name, (value, replacement) in cases.items():
                with self.subTest(module=module_name, constant=name):
                    with self.assertWarnsMessage(DeprecationWarning, replacement):
                        self.assertEqual(value, getattr(module, name))

    def test__every_constant(self):
        """Every old constant has a replacement in app_settings."""
        from adminlte2_pdq import constants

        for name in constants._REPLACEMENTS:
            with self.subTest(constant=name), warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                getattr(constants, name)

    def test__unknown_name(self):
        """A name that was never a constant raises AttributeError."""
        from adminlte2_pdq import constants

        with self.assertRaisesMessage(AttributeError, "has no attribute 'NOT_A_CONSTANT'"):
            constants.NOT_A_CONSTANT  # noqa: B018
