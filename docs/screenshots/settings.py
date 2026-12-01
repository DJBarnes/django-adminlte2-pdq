"""
Settings for the docs screenshots: the test project's settings, plus the Blog app from the admin docs' examples.

Run the screenshot script with them: uv run pytest --ds docs.screenshots.settings docs/screenshots/take_screenshots.py
"""

# Internal Imports.
from tests.django_adminlte2_pdq.django_test_project.settings import *  # noqa: F403
from tests.django_adminlte2_pdq.django_test_project.settings import INSTALLED_APPS


INSTALLED_APPS = (*INSTALLED_APPS, "docs.screenshots.examples.blog.apps.BlogConfig")
