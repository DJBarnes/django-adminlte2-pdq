"""
Tests for the sample form.
"""

# System Imports.
import importlib
import warnings

# Third-Party Imports.
import django
from django.test import SimpleTestCase

# Internal Imports.
from adminlte2_pdq import forms


class SampleFormTestCase(SimpleTestCase):
    """The sample form's fields."""

    def test__no_warnings(self):
        """Creating the form's fields raises no warnings. Django 5.0 to 5.2 warn about a URLField without
        assume_scheme."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            importlib.reload(forms)

        self.assertEqual([], [str(warning.message) for warning in caught])

    def test__url_field_scheme(self):
        """The URL field assumes "https" on Django versions that have assume_scheme, as Django 6.0 does."""
        cleaned = forms.SampleForm().fields["sample_url"].clean("example.com")

        expected = "https://example.com" if django.VERSION >= (5, 0) else "http://example.com"
        self.assertEqual(expected, cleaned)
