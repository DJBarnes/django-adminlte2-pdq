"""
Tests for the package's files.
"""

# System Imports.
from pathlib import Path

# Third-Party Imports.
from django.test import SimpleTestCase

# Internal Imports.
import adminlte2_pdq


class PackageTestCase(SimpleTestCase):
    """Files the package ships, besides its code, templates, and static files."""

    def test__py_typed(self):
        """The PEP 561 py.typed marker, which tells type checkers to use the package's type hints."""
        self.assertTrue((Path(adminlte2_pdq.__file__).parent / "py.typed").is_file())
