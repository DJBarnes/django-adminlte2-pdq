"""
Tests for docs/release_notes.py, which converts a version's changelog section to Markdown for its GitHub release.
"""

# System Imports.
import importlib.util
import io
import re
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

# Third-Party Imports.
from django.test import SimpleTestCase


# Module Variables.
SCRIPT = Path(__file__).resolve().parents[3] / "docs" / "release_notes.py"
# The script isn't in a package, so it's loaded from its file.
_spec = importlib.util.spec_from_file_location("release_notes", SCRIPT)
assert _spec and _spec.loader
release_notes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_notes)

BASE = "https://django-adminlte2-pdq.readthedocs.io/en/1.0.0"
PAGE = """\
My Page
*******

Some text.

A Section
=========

More text.
"""
HISTORY = """\
Version History
***************

1.0.0 - First Release
=====================

Upgrading
---------

* **Changed: one thing.** A ``code`` value, wrapped
  over two lines. See :doc:`page` and :ref:`page:a section`.

  * A nested item.
  * Another nested item.

* Named links: :doc:`the page <page>`, :ref:`that part <page:A Section>`, and
  `a site <https://example.com>`_.

  =========  =========
  Old        New
  =========  =========
  ``A|B``    ``C``
  =========  =========

A closing paragraph.

0.9.0
=====

* Older.
"""
EXPECTED = f"""\
## Upgrading

- **Changed: one thing.** A `code` value, wrapped over two lines. See [My Page]({BASE}/page.html) and \
[A Section]({BASE}/page.html#a-section).
  - A nested item.
  - Another nested item.
- Named links: [the page]({BASE}/page.html), [that part]({BASE}/page.html#a-section), and \
[a site](https://example.com).

  | Old | New |
  | --- | --- |
  | `A\\|B` | `C` |

A closing paragraph.
"""


class ReleaseNotesTestCase(SimpleTestCase):
    """Converting a changelog section, on a small docs folder with one of each thing the changelog uses."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.docs = Path(folder.name)
        (self.docs / "page.rst").write_text(PAGE, encoding="utf-8")
        self.write_history(HISTORY)

    def write_history(self, text):
        (self.docs / "version_history.rst").write_text(text, encoding="utf-8")

    def history_with(self, line):
        """The version history with one more line in the 1.0.0 section."""
        return HISTORY.replace("A closing paragraph.", line)

    def test__notes(self):
        self.assertEqual(("1.0.0 - First Release", EXPECTED), release_notes.release_notes("1.0.0", self.docs))

    def test__version_without_title(self):
        """A heading of just the version is the title, and the last section ends at the end of the file."""
        self.assertEqual(("0.9.0", "- Older.\n"), release_notes.release_notes("0.9.0", self.docs))

    def test__anchor(self):
        """The ids that docutils gives sections."""
        for title, expected in {
            "ADMINLTE2_VERSION": "adminlte2-version",
            "Type Checking the Menu": "type-checking-the-menu",
            "Python 3.11+, Café": "python-3-11-cafe",
            "2. Numbered": "numbered",
        }.items():
            with self.subTest(title=title):
                self.assertEqual(expected, release_notes.anchor(title))

    def test__errors(self):
        """Anything the script can't convert raises, so the release workflow stops before publishing."""
        for name, (version, history, message) in {
            "missing version": ("2.0.0", HISTORY, "no section for 2.0.0"),
            "missing page": ("1.0.0", self.history_with(":doc:`other`"), "No docs page other"),
            "missing section": ("1.0.0", self.history_with(":ref:`page:Nowhere`"), "No section 'Nowhere'"),
            "other role": ("1.0.0", self.history_with(":class:`Thing`"), "Can't convert ':class:`'"),
            "default role": ("1.0.0", self.history_with("A `thing`."), "Can't convert '`'"),
            "substitution": ("1.0.0", self.history_with("A |name| here."), "Can't convert '|n'"),
            "directive": ("1.0.0", self.history_with(".. note::"), "directive or comment: .. note::"),
            "indented block": ("1.0.0", self.history_with("Text:\n\n    code"), "indented block: code"),
            "misaligned line": ("1.0.0", self.history_with("Term\n    Definition"), "indented block: Definition"),
        }.items():
            with self.subTest(error=name):
                self.write_history(history)
                with self.assertRaisesMessage(release_notes.ReleaseNotesError, message):
                    release_notes.release_notes(version, self.docs)

    def test__main(self):
        """The command prints the notes, or the title with --title, or an error."""
        for args, expected in (([], EXPECTED), (["--title"], "1.0.0 - First Release\n")):
            with self.subTest(args=args):
                output = io.StringIO()
                with redirect_stdout(output):
                    release_notes.main(["1.0.0", "--docs", str(self.docs), *args])
                self.assertEqual(expected, output.getvalue())

        with self.assertRaises(SystemExit) as exit_error, redirect_stderr(io.StringIO()):
            release_notes.main(["2.0.0", "--docs", str(self.docs)])
        self.assertEqual("error: The version history has no section for 2.0.0.", exit_error.exception.code)


class ChangelogTestCase(SimpleTestCase):
    """The project's own changelog converts, so every release, including the next one, gets its notes."""

    def test__every_section_converts(self):
        """Each version's section, and the Unreleased one, converts with links to existing docs pages and sections.
        A link's section is checked by the script itself, which raises for a section the page doesn't have."""
        history = (release_notes.DOCS / "version_history.rst").read_text(encoding="utf-8")
        versions = re.findall(r"^(\d+\.\d+\.\d+|Unreleased)(?: - .*)?\n=+$", history, re.M)

        self.assertIn("0.5.0", versions)
        for version in versions:
            with self.subTest(version=version):
                _title, notes = release_notes.release_notes(version)
                self.assertTrue(notes.strip())
                for page in re.findall(rf"\]\({re.escape(release_notes.READ_THE_DOCS)}/[^/]+/([^)#]+)\.html", notes):
                    self.assertTrue((release_notes.DOCS / f"{page}.rst").is_file(), page)
