"""
Tests for the showviews management command.
"""

# System Imports.
from io import StringIO

# Third-Party Imports.
from django.core.management import call_command
from django.test import SimpleTestCase


def _views_by_section():
    """Run showviews, and return the URL names it lists under each section heading."""
    output = StringIO()
    call_command("showviews", stdout=output)
    sections = {}
    section = None
    for line in output.getvalue().splitlines():
        if line.startswith("===== ") and " Views - " in line:
            section = line.split(" Views - ")[1].split(" =")[0]
            sections[section] = set()
        elif section and line.startswith("|"):
            sections[section].add(line.strip("| ").split("|")[-1].strip())
    return sections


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
