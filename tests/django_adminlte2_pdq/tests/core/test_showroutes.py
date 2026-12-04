"""
Tests for the showroutes management command.
"""

# System Imports.
from io import StringIO

# Third-Party Imports.
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase
from django.urls import reverse


def _rows(*args):
    """Run showroutes, and return the (app name, URL pattern, URL name) rows it lists."""
    output = StringIO()
    call_command("showroutes", *args, stdout=output)
    rows = []
    for line in output.getvalue().splitlines():
        if line.startswith("|") and "Url Pattern" not in line:
            app_name, pattern, name = (cell.strip() for cell in line.strip("|").split("|"))
            rows.append((app_name, pattern, name))
    return rows


class ShowRoutesCommandTestCase(SimpleTestCase):
    """showroutes lists every URL of the project."""

    def test__names_match_reverse(self):
        """Each URL's name has the app name of the include() it's in, if any, so it reverses to its pattern. URLs after
        an include() don't get its app name."""
        rows = _rows()
        for _app_name, pattern, name in rows:
            # Patterns with arguments, such as <uidb64>, need arguments to reverse.
            if name == "None" or "<" in pattern:
                continue
            with self.subTest(view=name):
                self.assertEqual(reverse(name), f"/{pattern}")

        self.assertIn(("", "accounts/login/", "login"), rows)

    def test__hide_admin_routes(self):
        """--hide-admin-routes leaves out the admin's URLs."""
        self.assertIn("admin", {app_name for app_name, _pattern, _name in _rows()})
        self.assertNotIn("admin", {app_name for app_name, _pattern, _name in _rows("--hide-admin-routes")})

    def test__columns(self):
        """The column options add and remove columns, and the URL patterns and names can't both be hidden."""
        output = StringIO()
        call_command("showroutes", "--hide-url-patterns", "--show-lookup-strings", stdout=output)
        header = next(line for line in output.getvalue().splitlines() if line.startswith("| App Name"))

        self.assertEqual(
            ["App Name", "Url Endpoint Name", "Lookup String"], [cell.strip() for cell in header.strip("|").split("|")]
        )
        with self.assertRaises(CommandError):
            call_command("showroutes", "--hide-url-patterns", "--hide-url-names", stdout=StringIO())
