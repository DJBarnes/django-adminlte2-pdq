"""
Tests for the showviews management command.
"""

# System Imports.
from io import StringIO

# Third-Party Imports.
from django.core.management import call_command
from django.test import SimpleTestCase
from django.urls import reverse


def _rows_by_section():
    """Run showviews, and return the (URL pattern, URL name) rows it lists under each section heading."""
    output = StringIO()
    call_command("showviews", stdout=output)
    sections = {}
    section = None
    for line in output.getvalue().splitlines():
        if line.startswith("===== ") and " Views - " in line:
            section = line.split(" Views - ")[1].split(" =")[0]
            sections[section] = set()
        elif section and line.startswith("|"):
            _app_name, pattern, name = (cell.strip() for cell in line.strip("|").split("|"))
            sections[section].add((pattern, name))
    return sections


def _views_by_section():
    """Run showviews, and return the URL names it lists under each section heading."""
    return {section: {name for _pattern, name in rows} for section, rows in _rows_by_section().items()}


class ShowViewsCommandTestCase(SimpleTestCase):
    """showviews lists each view under the package decorator or mixin it uses."""

    def test__views_by_decorator_and_mixin(self):
        """Function views are listed by their decorator, and class views by their mixin."""
        sections = _views_by_section()
        expected = {
            "Allow Anonymous Access": ("function-allow-anonymous-access",),
            "Login Required": ("function-login-required", "class-login-required"),
            "Allow Without Permissions": ("function-allow-without-permissions",),
            "One Permission Required": ("function-one-permission-required",),
            "Permission Required": ("function-full-permissions-required",),
        }
        for section, names in expected.items():
            for name in names:
                with self.subTest(section=section, view=name):
                    self.assertIn(f"adminlte2_pdq_tests:{name}", sections[section])

    def test__views_without_package_decorators(self):
        """Views without the package's decorators or mixins aren't listed."""
        listed = set().union(*_views_by_section().values())

        for name in ("function-standard", "function-django-login-required"):
            with self.subTest(view=name):
                self.assertNotIn(f"adminlte2_pdq_tests:{name}", listed)

    def test__full_url_patterns(self):
        """Each view's pattern includes the prefixes of the include() calls it's in, so it matches the view's URL."""
        rows = set().union(*_rows_by_section().values())
        # Every listed view of the test project and the package has a URL without arguments.
        for pattern, name in rows:
            with self.subTest(view=name):
                self.assertEqual(reverse(name), f"/{pattern}")
