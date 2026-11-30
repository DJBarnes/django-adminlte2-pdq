"""
Tests for the package's static files and the template references to them.
"""

# System Imports.
import re
import tempfile
from pathlib import Path

# Third-Party Imports.
import django
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import SimpleTestCase, override_settings

# Internal Imports.
import adminlte2_pdq


# Found from the package itself, so the test doesn't depend on where this file sits.
PACKAGE_DIR = Path(adminlte2_pdq.__file__).resolve().parent
STATIC_DIR = PACKAGE_DIR / "static"
TEMPLATE_DIR = PACKAGE_DIR / "templates"
PDQ_STATIC_DIR = STATIC_DIR / "adminlte2_pdq"

MANIFEST_STORAGE = "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"


class StaticFilesTestCase(SimpleTestCase):
    """Tests for files under adminlte2_pdq/static/adminlte2_pdq/."""

    def test__template_static_references_exist(self):
        """Every {% static %} path in the package templates exists in the package's static files.

        Paths under admin/ are Django admin's own static files, so they are not checked here.
        """
        pattern = re.compile(r"""{%\s*static\s+['"]((?!admin/)[^'"]+)['"]\s*%}""")
        templates = list(TEMPLATE_DIR.rglob("*.html"))
        self.assertTrue(templates, f"No templates found in {TEMPLATE_DIR}.")
        for template in templates:
            for path in pattern.findall(template.read_text(encoding="utf-8")):
                with self.subTest(template=str(template.relative_to(TEMPLATE_DIR)), path=path):
                    self.assertTrue((STATIC_DIR / path).is_file(), f"{path} does not exist.")

    def test__css_imports_exist(self):
        """Every @import in the package CSS points at a file that exists."""
        pattern = re.compile(r"""@import\s+["']([^"']+)["']""")
        stylesheets = list(PDQ_STATIC_DIR.rglob("*.css"))
        self.assertTrue(stylesheets, f"No stylesheets found in {PDQ_STATIC_DIR}.")
        for stylesheet in stylesheets:
            for path in pattern.findall(stylesheet.read_text(encoding="utf-8")):
                with self.subTest(stylesheet=str(stylesheet.relative_to(PDQ_STATIC_DIR)), path=path):
                    self.assertTrue((stylesheet.parent / path).resolve().is_file(), f"{path} does not exist.")

    def test__cdn_files_have_integrity_hashes(self):
        """Every script and stylesheet that the production templates load from a CDN has an integrity hash, so the
        browser refuses a file that differs from the one the package was tested with."""
        pattern = re.compile(r"""<(?:script|link)\b[^>]*\b(?:src|href)="https://[^>]*>""")
        templates = list((TEMPLATE_DIR / "adminlte2" / "partials").rglob("*_prod.html"))
        self.assertTrue(templates, "No production templates found.")
        for template in templates:
            for tag in pattern.findall(template.read_text(encoding="utf-8")):
                with self.subTest(template=template.name, tag=tag[:80]):
                    self.assertIn('integrity="sha', tag)
                    self.assertIn('crossorigin="anonymous"', tag)

    def test__collectstatic_with_manifest_storage(self):
        """collectstatic works with ManifestStaticFilesStorage, which fails on any url(), @import, or source map that
        points at a missing file, in any static file, vendored ones included. The stylesheets then load by their
        hashed names, including each consistent colors file, whose path the template builds from the part."""
        if django.VERSION >= (4, 2):
            storage_settings = {
                "STORAGES": {
                    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                    "staticfiles": {"BACKEND": MANIFEST_STORAGE},
                }
            }
        else:
            storage_settings = {"STATICFILES_STORAGE": MANIFEST_STORAGE}

        with tempfile.TemporaryDirectory() as static_root:
            with override_settings(STATIC_ROOT=static_root, **storage_settings):
                call_command("collectstatic", interactive=False, verbosity=0)
                with override_settings(ADMINLTE2_CONSISTENT_COLORS=True):
                    styles = render_to_string("adminlte2/partials/_styles.html")

            self.assertTrue((Path(static_root) / "staticfiles.json").is_file())
            for part in ("backgrounds", "tables", "buttons", "default"):
                with self.subTest(part=part):
                    self.assertRegex(styles, rf"css/extra-colors/consistent-colors/{part}\.[0-9a-f]{{12}}\.css")
